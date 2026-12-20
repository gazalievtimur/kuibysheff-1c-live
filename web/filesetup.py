"""First-boot layout for /data: configs, Caddy, SearXNG secret, daemon.toml."""

from __future__ import annotations

import json
import os
import re
import secrets
import subprocess
import uuid
from pathlib import Path

DATA = Path(os.environ.get("DATA_DIR", "/data"))
APP = Path(os.environ.get("REPO_ROOT", "/app"))
SETTINGS_PATH = DATA / "settings.json"
REGISTRY_PATH = DATA / "configs" / "registry.json"

AGENTS = ("1c-analyst", "1c-architect", "1c-reviewer", "1c-yaxunit", "1c-coder", "1c-vanessa")


def embeddings_api_key() -> str:
    settings = load_settings()
    return str(settings.get("embeddings", {}).get("api_key") or "")


def load_settings() -> dict:
    if not SETTINGS_PATH.is_file():
        return {}
    try:
        settings = json.loads(SETTINGS_PATH.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return {}
    if not isinstance(settings, dict):
        return {}
    if migrate_llm_catalog(settings):
        save_settings(settings)
    return settings


def save_settings(settings: dict) -> None:
    SETTINGS_PATH.parent.mkdir(parents=True, exist_ok=True)
    SETTINGS_PATH.write_text(json.dumps(settings, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def slugify(value: str, fallback: str = "item") -> str:
    text = re.sub(r"[^a-zA-Z0-9_-]+", "-", (value or "").strip().lower()).strip("-")
    return text or fallback


def provider_key_env(provider_id: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9_]+", "_", (provider_id or "").upper()).strip("_")
    return "LLM_KEY_" + (cleaned or "PROVIDER")


def agent_env_suffix(agent_id: str) -> str:
    return agent_id.upper().replace("-", "_")


def find_provider(settings: dict, provider_id: str) -> dict | None:
    for row in settings.get("llm_providers") or []:
        if isinstance(row, dict) and row.get("id") == provider_id:
            return row
    return None


def find_model(settings: dict, model_id: str) -> dict | None:
    for row in settings.get("llm_models") or []:
        if isinstance(row, dict) and row.get("id") == model_id:
            return row
    return None


def ensure_unique_id(existing: set[str], base: str) -> str:
    candidate = base
    index = 2
    while candidate in existing:
        candidate = f"{base}-{index}"
        index += 1
    existing.add(candidate)
    return candidate


def migrate_llm_catalog(settings: dict) -> bool:
    """Build llm_providers / llm_models / llm_agents from legacy llm once."""
    providers = settings.get("llm_providers")
    models = settings.get("llm_models")
    agents = settings.get("llm_agents")
    if isinstance(providers, list) or isinstance(models, list) or isinstance(agents, dict):
        changed = False
        if not isinstance(providers, list):
            settings["llm_providers"] = []
            changed = True
        if not isinstance(models, list):
            settings["llm_models"] = []
            changed = True
        if not isinstance(agents, dict):
            settings["llm_agents"] = {agent: "" for agent in AGENTS}
            changed = True
        else:
            for agent in AGENTS:
                if agent not in agents:
                    agents[agent] = ""
                    changed = True
        return changed

    legacy = settings.get("llm") if isinstance(settings.get("llm"), dict) else {}
    llm_url = str(legacy.get("base_url") or os.environ.get("KBSHFF_PROVIDER_BASE_URL") or os.environ.get("LLM_BASE_URL") or "https://api.openai.com/v1")
    llm_key = str(legacy.get("api_key") or os.environ.get("OPENAI_API_KEY") or os.environ.get("LLM_API_KEY") or "")
    legacy_models = legacy.get("models") if isinstance(legacy.get("models"), dict) else {}
    fallback_model = os.environ.get("KBSHFF_PROVIDER_MODEL") or "gpt-4o"

    provider_id = "default"
    settings["llm_providers"] = [{
        "id": provider_id,
        "alias": "Default",
        "base_url": llm_url,
        "api_key": llm_key,
    }]

    slug_to_model_id: dict[str, str] = {}
    catalog_models: list[dict] = []
    used_ids: set[str] = set()
    for agent in AGENTS:
        env_name = "KBSHFF_PROVIDER_MODEL_" + agent_env_suffix(agent)
        slug = str(legacy_models.get(agent) or os.environ.get(env_name) or fallback_model).strip() or fallback_model
        if slug not in slug_to_model_id:
            model_id = ensure_unique_id(used_ids, slugify(slug, "model"))
            slug_to_model_id[slug] = model_id
            catalog_models.append({
                "id": model_id,
                "alias": slug,
                "provider_id": provider_id,
                "model": slug,
            })
    settings["llm_models"] = catalog_models
    settings["llm_agents"] = {
        agent: slug_to_model_id.get(
            str(legacy_models.get(agent) or os.environ.get("KBSHFF_PROVIDER_MODEL_" + agent_env_suffix(agent)) or fallback_model).strip() or fallback_model,
            "",
        )
        for agent in AGENTS
    }
    return True


def default_settings() -> dict:
    llm_key = os.environ.get("OPENAI_API_KEY") or os.environ.get("LLM_API_KEY") or ""
    llm_url = os.environ.get("KBSHFF_PROVIDER_BASE_URL") or os.environ.get("LLM_BASE_URL") or "https://api.openai.com/v1"
    model = os.environ.get("KBSHFF_PROVIDER_MODEL") or "gpt-4o"
    provider_id = "default"
    used_model_ids: set[str] = set()
    slug_to_id: dict[str, str] = {}
    catalog_models: list[dict] = []
    agent_models: dict[str, str] = {}
    for agent in AGENTS:
        env_name = "KBSHFF_PROVIDER_MODEL_" + agent_env_suffix(agent)
        slug = os.environ.get(env_name) or model
        if slug not in slug_to_id:
            model_id = ensure_unique_id(used_model_ids, slugify(slug, "model"))
            slug_to_id[slug] = model_id
            catalog_models.append({
                "id": model_id,
                "alias": slug,
                "provider_id": provider_id,
                "model": slug,
            })
        agent_models[agent] = slug_to_id[slug]
    embed_url = os.environ.get("EMBEDDINGS_BASE_URL") or llm_url
    embed_key = os.environ.get("EMBEDDINGS_API_KEY") or llm_key
    embed_model = os.environ.get("EMBEDDINGS_MODEL") or "text-embedding-3-small"
    return {
        "llm_providers": [{
            "id": provider_id,
            "alias": "Default",
            "base_url": llm_url,
            "api_key": llm_key,
        }],
        "llm_models": catalog_models,
        "llm_agents": agent_models,
        "embeddings": {
            "base_url": embed_url,
            "api_key": embed_key,
            "model": embed_model,
            "model_sntx": os.environ.get("EMBEDDINGS_MODEL_SNTX") or "",
            "model_confdoc": os.environ.get("EMBEDDINGS_MODEL_CONFDOC") or "",
        },
    }


def resolve_agent_provider(settings: dict, agent_id: str) -> dict:
    """Return {base_url, model, api_key, api_key_env} for one agent or raise ValueError."""
    agents = settings.get("llm_agents") if isinstance(settings.get("llm_agents"), dict) else {}
    model_id = str(agents.get(agent_id) or "").strip()
    if not model_id:
        raise ValueError(f"для агента {agent_id} не выбрана модель")
    model_row = find_model(settings, model_id)
    if model_row is None:
        raise ValueError(f"модель {model_id} для агента {agent_id} не найдена")
    provider_row = find_provider(settings, str(model_row.get("provider_id") or ""))
    if provider_row is None:
        raise ValueError(f"провайдер модели {model_row.get('alias') or model_id} не найден")
    provider_id = str(provider_row.get("id") or "")
    model_slug = str(model_row.get("model") or "").strip()
    if not model_slug:
        raise ValueError(f"у модели {model_row.get('alias') or model_id} пустой slug")
    return {
        "base_url": str(provider_row.get("base_url") or "").strip() or "https://api.openai.com/v1",
        "model": model_slug,
        "api_key": str(provider_row.get("api_key") or ""),
        "api_key_env": provider_key_env(provider_id),
        "provider_id": provider_id,
        "model_id": model_id,
    }


def new_entity_id(alias: str, existing: set[str], fallback: str) -> str:
    base = slugify(alias, fallback)
    if base not in existing:
        existing.add(base)
        return base
    return ensure_unique_id(existing, f"{base}-{uuid.uuid4().hex[:6]}")


def render_sntx(settings: dict) -> str:
    emb = settings.get("embeddings") or {}
    model = emb.get("model_sntx") or emb.get("model") or "text-embedding-3-small"
    base = emb.get("base_url") or "https://api.openai.com/v1"
    return f"""platform_version: "8.3.27"
hbk_dir: /data/sntx-sem/hbk
data_dir: /data/sntx-sem/data
export_dir: /data/sntx-sem/data/export
index_dir: /data/sntx-sem/data/index

local_configs: []

bsp:
  enabled: false

embedding:
  provider: openai_compatible
  base_url: "{base}"
  model: "{model}"
  api_key_env: "EMBEDDINGS_API_KEY"
  query_prefix: ""
  passage_prefix: ""
  batch_size: 64
  timeout: 600

api:
  host: 127.0.0.1
  port: 18051

search:
  build_vector_index: false

mcp:
  log_level: INFO
  log_file: ""
"""


def render_confdoc(settings: dict) -> str:
    emb = settings.get("embeddings") or {}
    model = emb.get("model_confdoc") or emb.get("model") or "text-embedding-3-small"
    base = emb.get("base_url") or "https://api.openai.com/v1"
    key = str(emb.get("api_key") or "").replace("\\", "\\\\").replace('"', '\\"')
    return f"""source: /data/configs
output: /data/conf-doc/output

configuration: null

import_roots:
  - /app/harness/cf
  - /data/configs

embeddings:
  provider: openai
  base_url: "{base}"
  model: "{model}"
  openai_api_key: "{key}"
  batch_size: 64

faiss:
  index_type: flat

chunking:
  max_tokens: 1500
  overlap_tokens: 100

llm:
  provider: none

api:
  host: 127.0.0.1
  port: 18050
"""


def write_service_configs(settings: dict) -> None:
    sntx = DATA / "sntx-sem" / "config.yaml"
    conf = DATA / "conf-doc" / "config.yaml"
    sntx.parent.mkdir(parents=True, exist_ok=True)
    conf.parent.mkdir(parents=True, exist_ok=True)
    sntx.write_text(render_sntx(settings), encoding="utf-8")
    conf.write_text(render_confdoc(settings), encoding="utf-8")


def write_searx() -> None:
    dest = DATA / "searxng" / "settings.yml"
    dest.parent.mkdir(parents=True, exist_ok=True)
    template = (APP / "docker" / "searxng" / "settings.yml").read_text(encoding="utf-8")
    if dest.is_file() and "CHANGE_ME" not in dest.read_text(encoding="utf-8"):
        return
    secret = secrets.token_hex(32)
    dest.write_text(template.replace("CHANGE_ME", secret), encoding="utf-8")


def write_daemon() -> None:
    path = DATA / "code-index" / "daemon.toml"
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.is_file():
        return
    path.write_text(
        "[daemon]\nhttp_port = 0\nmax_concurrent_initial = 1\n",
        encoding="utf-8",
    )


def write_caddy() -> None:
    dest = DATA / "caddy" / "Caddyfile"
    dest.parent.mkdir(parents=True, exist_ok=True)
    password = os.environ.get("WEB_PASSWORD") or ""
    user = os.environ.get("WEB_USER") or "admin"
    auth = ""
    if password:
        hashed = subprocess.check_output(
            ["caddy", "hash-password", "--plaintext", password],
            text=True,
        ).strip()
        auth = f"\tbasic_auth {{\n\t\t{user} {hashed}\n\t}}\n"
    else:
        print(
            "WEB_PASSWORD is empty: portal :8080 has no Basic Auth; sidecar ports answer 401.",
            flush=True,
        )
    blocks = ["{\n\tadmin off\n\tauto_https off\n}\n"]
    blocks.append(
        ":8080 {\n\treverse_proxy 127.0.0.1:18080 {\n\t\tflush_interval -1\n\t}\n}\n"
    )
    sidecars = [
        (8050, "127.0.0.1:18050"),
        (8051, "127.0.0.1:18051"),
        (8888, "127.0.0.1:18888"),
    ]
    for port, upstream in sidecars:
        if auth:
            blocks.append(f":{port} {{\n{auth}\treverse_proxy {upstream}\n}}\n")
        else:
            blocks.append(f":{port} {{\n\trespond \"WEB_PASSWORD is empty\" 401\n}}\n")
    dest.write_text("\n".join(blocks), encoding="utf-8")


def ensure_registry() -> None:
    REGISTRY_PATH.parent.mkdir(parents=True, exist_ok=True)
    rows = []
    if REGISTRY_PATH.is_file():
        try:
            rows = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            rows = []
    if not any(row.get("id") == "sklad" for row in rows):
        from web.cfmeta import configuration_name

        cf = APP / "harness" / "cf"
        rows.insert(0, {
            "id": "sklad",
            "product_id": "sklad",
            "product_name": "Склад",
            "path": str(cf),
            "builtin": True,
            "conf_name": configuration_name(cf),
            "status": "pending",
            "embeddings": False,
            "job_id": "",
            "error": "",
        })
        REGISTRY_PATH.write_text(json.dumps(rows, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main() -> None:
    for name in (
        "logs", "code-index", "configs", "tasks", "ibs", "runs",
        "sntx-sem/hbk", "sntx-sem/data", "conf-doc/output", "searxng", "caddy", "jobs",
    ):
        (DATA / name).mkdir(parents=True, exist_ok=True)
    if not SETTINGS_PATH.is_file():
        save_settings(default_settings())
    write_service_configs(load_settings() or default_settings())
    write_searx()
    write_daemon()
    write_caddy()
    ensure_registry()


if __name__ == "__main__":
    main()
