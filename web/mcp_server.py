"""Streamable HTTP MCP for the service control plane.

Mounted at /mcp on the portal. Bearer tokens are the same as the REST admin API.
A browser session cookie is not accepted. Tool bodies call web.control and never
return API keys, host paths, or token secrets (except client_issue, once).
"""

import contextlib
import inspect
import json
from contextvars import ContextVar
from typing import Any

from mcp.server.fastmcp import FastMCP
from starlette.types import Receive, Scope, Send

from web import auth, control, runner
from web.auth import Principal

principal_var: ContextVar[Principal | None] = ContextVar("kbshff_mcp_principal", default=None)

_INSTRUCTIONS = (
    "Управление сервисом kuibysheff-1c-live. "
    "Ответы не содержат ключей API, путей хоста и текста токенов. "
    "Zip выгрузки конфигурации сюда не загружается: это POST /api/admin/v1/configs/upload или форма портала. "
    "Токен заявки читает только свою заявку и её лог, смотрит здоровье сервисов и переиндексирует конфигурацию этой заявки. "
    "Клиентский токен этот сервер не принимает."
)

_settings: dict[str, Any] = {
    "stateless_http": True,
    "json_response": True,
    "streamable_http_path": "/mcp",
}
try:
    from mcp.server.transport_security import TransportSecuritySettings
except ImportError:  # mcp 1.9 has no DNS-rebinding settings
    TransportSecuritySettings = None  # type: ignore[misc, assignment]
if TransportSecuritySettings is not None:
    # Remote clients use the laptop hostname. Bearer auth is the access check.
    _settings["transport_security"] = TransportSecuritySettings(enable_dns_rebinding_protection=False)

mcp = FastMCP("kuibysheff", instructions=_INSTRUCTIONS, **_settings)


def _principal() -> Principal:
    found = principal_var.get()
    if found is None or found.role not in {"operator", "job"}:
        raise control.ControlError(401, "нужна авторизация")
    return found


def _operator_only(principal: Principal) -> None:
    if principal.role != "operator":
        raise control.ControlError(403, "нужен оператор")


def _call(action):
    try:
        return action()
    except control.ControlError as exc:
        raise RuntimeError(exc.message) from None


def _config_row(row: dict) -> dict:
    return {
        "id": row.get("id") or "",
        "product_name": row.get("product_name") or "",
        "conf_name": row.get("conf_name") or "",
        "status": row.get("status") or "",
        "embeddings": bool(row.get("embeddings")),
        "error": control.public_error(str(row.get("error") or "")),
    }


def _new_manager():
    from mcp.server.streamable_http_manager import StreamableHTTPSessionManager

    kwargs: dict[str, Any] = {
        "app": mcp._mcp_server,
        "event_store": getattr(mcp, "_event_store", None),
        "json_response": mcp.settings.json_response,
        "stateless": mcp.settings.stateless_http,
    }
    if "security_settings" in inspect.signature(StreamableHTTPSessionManager).parameters:
        kwargs["security_settings"] = getattr(mcp.settings, "transport_security", None)
    return StreamableHTTPSessionManager(**kwargs)


def _live_manager():
    """Session manager for this process. A finished manager cannot run twice."""
    if mcp._session_manager is None:
        mcp.streamable_http_app()
    manager = mcp.session_manager
    if not getattr(manager, "_has_started", False):
        return manager
    fresh = _new_manager()
    mcp._session_manager = fresh
    return fresh


class McpEndpoint:
    """ASGI app for POST/GET/DELETE /mcp. Uses the live session manager."""

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        await mcp.session_manager.handle_request(scope, receive, send)


@contextlib.asynccontextmanager
async def open_session():
    async with _live_manager().run():
        yield


class McpBearerMiddleware:
    """Authorize /mcp with a bearer token and store the principal for tools."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        path = scope.get("path") or ""
        if path != "/mcp" and not path.startswith("/mcp/"):
            await self.app(scope, receive, send)
            return
        header = _header(scope, b"authorization")
        if not header.lower().startswith("bearer "):
            await _json(send, 401, "нужна авторизация")
            return
        principal = auth.resolve_token(header[7:].strip())
        if principal is None:
            await _json(send, 401, "нужна авторизация")
            return
        if principal.role not in {"operator", "job"}:
            await _json(send, 403, "недостаточно прав")
            return
        token = principal_var.set(principal)
        try:
            await self.app(scope, receive, send)
        finally:
            principal_var.reset(token)


def _header(scope: Scope, name: bytes) -> str:
    for key, value in scope.get("headers") or []:
        if key.lower() == name:
            return value.decode("latin-1")
    return ""


async def _json(send: Send, status: int, message: str) -> None:
    body = json.dumps({"error": message}, ensure_ascii=False).encode("utf-8")
    await send({
        "type": "http.response.start",
        "status": status,
        "headers": [
            (b"content-type", b"application/json; charset=utf-8"),
            (b"content-length", str(len(body)).encode("ascii")),
        ],
    })
    await send({"type": "http.response.body", "body": body})


@mcp.tool(description=(
    "Прочитать настройки: провайдеры без ключей (только api_key_set), модели, "
    "привязки агентов и эмбеддинги. Ничего не меняет и секреты не возвращает. "
    "Токен заявки получит отказ."
))
def settings_get() -> dict[str, Any]:
    return _call(lambda: control.settings_view(_principal()))


@mcp.tool(description=(
    "Добавить LLM-провайдера. Ключ сохраняется и в ответ не попадает. "
    "Доступность не проверяет — для этого provider_check. Токен заявки получит отказ."
))
def provider_add(alias: str, base_url: str, api_key: str) -> dict[str, Any]:
    return _call(lambda: control.add_provider(_principal(), alias, base_url, api_key))


@mcp.tool(description=(
    "Изменить провайдера. Пустой api_key при keep_key=true оставляет прежний ключ. "
    "keep_key=false и пустой api_key стирают ключ. Ключ в ответ не возвращается. "
    "Токен заявки получит отказ."
))
def provider_update(
    provider_id: str,
    alias: str,
    base_url: str,
    api_key: str = "",
    keep_key: bool = True,
) -> dict[str, Any]:
    def run() -> dict[str, Any]:
        principal = _principal()
        control.update_provider(principal, provider_id, alias, base_url, api_key, keep_key)
        return {"ok": True}

    return _call(run)


@mcp.tool(description=(
    "Удалить провайдера. Если у него ещё есть модели, сервер откажется. "
    "Не останавливает прогоны. Токен заявки получит отказ."
))
def provider_delete(provider_id: str) -> dict[str, Any]:
    def run() -> dict[str, Any]:
        control.delete_provider(_principal(), provider_id)
        return {"ok": True}

    return _call(run)


@mcp.tool(description=(
    "Проверить, что провайдер отвечает на /models. Ключ в ответ не возвращается. "
    "Настройки не меняет. Токен заявки получит отказ."
))
def provider_check(provider_id: str) -> dict[str, Any]:
    def run() -> dict[str, Any]:
        ok, detail = control.check_provider(_principal(), provider_id)
        return {"ok": ok, "detail": control.redact(detail)}

    return _call(run)


@mcp.tool(description=(
    "Добавить модель: alias, id провайдера и slug модели у провайдера. "
    "Не назначает модель агентам — для этого agents_set. Токен заявки получит отказ."
))
def model_add(alias: str, provider_id: str, model: str) -> dict[str, Any]:
    return _call(lambda: control.add_model(_principal(), alias, provider_id, model))


@mcp.tool(description=(
    "Изменить модель: alias, провайдера и slug. Не меняет ключ провайдера. "
    "Токен заявки получит отказ."
))
def model_update(model_id: str, alias: str, provider_id: str, model: str) -> dict[str, Any]:
    def run() -> dict[str, Any]:
        control.update_model(_principal(), model_id, alias, provider_id, model)
        return {"ok": True}

    return _call(run)


@mcp.tool(description=(
    "Удалить модель. Если она выбрана у агента, сервер откажется. "
    "Токен заявки получит отказ."
))
def model_delete(model_id: str) -> dict[str, Any]:
    def run() -> dict[str, Any]:
        control.delete_model(_principal(), model_id)
        return {"ok": True}

    return _call(run)


@mcp.tool(description=(
    "Назначить агентам модели. Ключи — id агентов (1c-analyst, 1c-architect, "
    "1c-reviewer, 1c-yaxunit, 1c-coder, 1c-vanessa), значения — id моделей из settings_get. "
    "Передавай только тех агентов, которых меняешь: остальные сохраняются. "
    "Пустая строка снимает выбор. Токен заявки получит отказ."
))
def agents_set(agents: dict[str, str]) -> dict[str, Any]:
    def run() -> dict[str, Any]:
        principal = _principal()
        current = dict(control.settings_view(principal)["agents"])
        current.update({str(key): str(value) for key, value in agents.items()})
        control.save_agents(principal, current)
        return {"ok": True, "agents": control.settings_view(principal)["agents"]}

    return _call(run)


@mcp.tool(description=(
    "Сохранить эмбеддинги и перезапустить sntx-sem и conf-doc. "
    "Пустой api_key при keep_key=true оставляет прежний ключ. Ключ в ответ не возвращается. "
    "Если сменилась модель или размерность, старые индексы несовместимы — вызови configs_reindex. "
    "Токен заявки получит отказ."
))
def embeddings_set(
    base_url: str,
    model: str = "",
    model_sntx: str = "",
    model_confdoc: str = "",
    api_key: str = "",
    keep_key: bool = True,
) -> dict[str, Any]:
    def run() -> dict[str, Any]:
        notice = control.save_embeddings(_principal(), {
            "base_url": base_url,
            "model": model,
            "model_sntx": model_sntx,
            "model_confdoc": model_confdoc,
            "api_key": api_key,
            "keep_key": keep_key,
        })
        return {"notice": notice}

    return _call(run)


@mcp.tool(description=(
    "Проверить эмбеддинги запросом к API. Настройки не меняет, ключ не возвращает. "
    "Токен заявки получит отказ."
))
def embeddings_check() -> dict[str, Any]:
    def run() -> dict[str, Any]:
        ok, detail = control.check_embeddings(_principal())
        return {"ok": ok, "detail": control.redact(detail)}

    return _call(run)


@mcp.tool(description=(
    "Список конфигураций без путей на диске. Не загружает архив и не запускает индексацию. "
    "Токен заявки получит отказ."
))
def configs_list() -> list[dict[str, Any]]:
    return _call(lambda: [_config_row(row) for row in control.list_configs(_principal())])


@mcp.tool(description=(
    "Удалить загруженную конфигурацию. Встроенную учебную конфигурацию сервер не удаляет. "
    "Новый zip этим инструментом не загружается. Токен заявки получит отказ."
))
def config_delete(config_id: str) -> dict[str, Any]:
    def run() -> dict[str, Any]:
        control.delete_config(_principal(), config_id)
        return {"ok": True}

    return _call(run)


@mcp.tool(description=(
    "Переиндексировать одну уже загруженную конфигурацию. "
    "Не принимает архив и не меняет чужую заявку. Токен заявки получит отказ: "
    "для своей заявки есть job_reindex."
))
def config_reindex(config_id: str) -> dict[str, Any]:
    def run() -> dict[str, Any]:
        control.reindex_config(_principal(), config_id)
        return {"config_id": config_id, "status": "indexing"}

    return _call(run)


@mcp.tool(description=(
    "Переиндексировать все конфигурации. Долго и перезаписывает индексы. "
    "Токен заявки получит отказ."
))
def configs_reindex() -> dict[str, Any]:
    def run() -> dict[str, Any]:
        control.reindex_all(_principal())
        return {"ok": True}

    return _call(run)


@mcp.tool(description=(
    "Здоровье служебных процессов. Оператор видит краткую деталь, токен заявки — только ok или down. "
    "Ничего не перезапускает."
))
def services_list() -> list[dict[str, Any]]:
    def run() -> list[dict[str, Any]]:
        rows = control.services_view(_principal())
        return [
            {"id": row.get("id") or "", "ok": bool(row.get("ok")), "detail": control.redact(str(row.get("detail") or ""))}
            for row in rows
        ]

    return _call(run)


@mcp.tool(description=(
    "Перезапустить один служебный процесс: code-index, conf-doc, sntx-sem, searxng, mcp-searxng. "
    "Портал и текущий прогон не останавливает. Токен заявки получит отказ."
))
def service_restart(service_id: str) -> dict[str, Any]:
    return _call(lambda: control.restart_service(_principal(), service_id))


@mcp.tool(description=(
    "Список заявок: id, заголовок, вид артефакта, статус. Без логов и путей. "
    "Токен заявки получит отказ — своя заявка читается через job_get."
))
def jobs_list() -> list[dict[str, Any]]:
    def run() -> list[dict[str, Any]]:
        _operator_only(_principal())
        return runner.list_tasks()

    return _call(run)


@mcp.tool(description=(
    "Статус заявки: стадия, ошибка без путей хоста, готов ли бинарник. "
    "Лог не возвращает — для этого job_log. Токен заявки читает только свою заявку."
))
def job_get(job_id: str) -> dict[str, Any]:
    def run() -> dict[str, Any]:
        view = control.job_status_view(_principal(), job_id)
        view["error"] = control.public_error(str(view.get("error") or ""))
        return view

    return _call(run)


@mcp.tool(description=(
    "Кусок лога заявки с позиции offset. В тексте вырезаны пути хоста и секреты. "
    "Следующий вызов передаёт возвращённый offset. Токен заявки читает только свой лог."
))
def job_log(job_id: str, offset: int = 0) -> dict[str, Any]:
    def run() -> dict[str, Any]:
        payload = control.job_log(_principal(), job_id, offset)
        payload["text"] = control.redact(str(payload.get("text") or ""))
        return payload

    return _call(run)


@mcp.tool(description=(
    "Переиндексировать конфигурацию заявки job_id. Берётся config_id из записи заявки, "
    "передать другой нельзя. Токен заявки — только своя заявка."
))
def job_reindex(job_id: str) -> dict[str, Any]:
    return _call(lambda: control.reindex_job(_principal(), job_id))


@mcp.tool(description=(
    "Остановить текущий прогон. Заявку не удаляет и токены не отзывает. "
    "Токен заявки получит отказ."
))
def job_stop() -> dict[str, Any]:
    def run() -> dict[str, Any]:
        control.stop_job(_principal())
        return {"ok": True}

    return _call(run)


@mcp.tool(description=(
    "Список клиентских токенов: id, подпись, отозван ли. Секрет не возвращается. "
    "Токен заявки получит отказ."
))
def clients_list() -> list[dict[str, Any]]:
    return _call(lambda: control.list_client_tokens(_principal()))


@mcp.tool(description=(
    "Выпустить клиентский токен. Секрет в поле token показывается один раз и в clients_list не попадает. "
    "Прав оператора не даёт. Токен заявки получит отказ."
))
def client_issue(label: str = "") -> dict[str, Any]:
    return _call(lambda: control.issue_client(_principal(), label))


@mcp.tool(description=(
    "Отозвать клиентский токен по id из clients_list. Сам секрет не принимается. "
    "Токен заявки получит отказ."
))
def client_revoke(token_id: str) -> dict[str, Any]:
    def run() -> dict[str, Any]:
        control.revoke_client(_principal(), token_id)
        return {"ok": True}

    return _call(run)


# Build the session manager once. The portal mounts McpEndpoint at /mcp,
# not this Starlette app: its own route would nest the path to /mcp/mcp.
mcp.streamable_http_app()
