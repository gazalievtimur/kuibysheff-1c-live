#!/bin/bash
# Mirror web/runner.py _provider_env() for CLI / resume.
# Source AFTER .env (or from harness/run.sh) so portal assignments win.
# Usage: . harness/notes/_export_portal_provider_env.sh
HOST="${KUIBYSHEFF_HOST:-/home/aidev/kuibysheff-host}"
SETTINGS="${PORTAL_SETTINGS:-$HOST/settings.json}"
if [[ -n "${DATA_DIR:-}" && -f "${DATA_DIR}/settings.json" ]]; then
  SETTINGS="${DATA_DIR}/settings.json"
fi
if [[ ! -f "$SETTINGS" ]]; then
  echo "portal settings missing: $SETTINGS (skip provider overlay)" >&2
  return 0 2>/dev/null || true
fi
TMP="$(mktemp)"
python3 - "$SETTINGS" "$TMP" <<'PY'
import json
import re
import sys
from pathlib import Path

AGENTS = ("1c-analyst", "1c-architect", "1c-reviewer", "1c-yaxunit", "1c-coder", "1c-vanessa")


def agent_env_suffix(agent_id: str) -> str:
    return agent_id.upper().replace("-", "_")


def provider_key_env(provider_id: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9_]+", "_", (provider_id or "").upper()).strip("_")
    return "LLM_KEY_" + (cleaned or "PROVIDER")


settings = Path(sys.argv[1])
out = Path(sys.argv[2])
data = json.loads(settings.read_text(encoding="utf-8"))
agents = data.get("llm_agents") if isinstance(data.get("llm_agents"), dict) else {}
models = {m.get("id"): m for m in (data.get("llm_models") or []) if isinstance(m, dict)}
providers = {p.get("id"): p for p in (data.get("llm_providers") or []) if isinstance(p, dict)}

bindings = {}
for agent in AGENTS:
    mid = str(agents.get(agent) or "").strip()
    if not mid:
        continue
    model_row = models.get(mid)
    if not model_row:
        print(f"portal warn: model id {mid} for {agent} missing", file=sys.stderr)
        continue
    prov = providers.get(str(model_row.get("provider_id") or ""))
    if not prov:
        print(f"portal warn: provider for {agent} missing", file=sys.stderr)
        continue
    slug = str(model_row.get("model") or "").strip()
    if not slug:
        print(f"portal warn: empty slug for {agent}", file=sys.stderr)
        continue
    bindings[agent] = {
        "base_url": str(prov.get("base_url") or "").strip() or "https://api.openai.com/v1",
        "model": slug,
        "api_key": str(prov.get("api_key") or ""),
        "api_key_env": provider_key_env(str(prov.get("id") or "")),
    }
    print(f"portal {agent} -> {slug}", file=sys.stderr)

if not bindings:
    print("portal: no agent model bindings (skip)", file=sys.stderr)
    out.write_text("", encoding="utf-8")
    raise SystemExit(0)

# Same order as web.runner._provider_env: first agent in AGENTS with a binding.
first_agent = next(a for a in AGENTS if a in bindings)
first = bindings[first_agent]
lines = [
    f"export KBSHFF_PROVIDER_BASE_URL={json.dumps(first['base_url'])}",
    f"export KBSHFF_PROVIDER_API_KEY_ENV={json.dumps(first['api_key_env'])}",
    f"export KBSHFF_PROVIDER_MODEL={json.dumps(first['model'] or 'gpt-4o')}",
]
for agent, binding in bindings.items():
    suf = agent_env_suffix(agent)
    model = binding["model"] or first["model"] or "gpt-4o"
    lines.append(f"export KBSHFF_PROVIDER_BASE_URL_{suf}={json.dumps(binding['base_url'])}")
    lines.append(f"export KBSHFF_PROVIDER_MODEL_{suf}={json.dumps(model)}")
    lines.append(f"export KBSHFF_PROVIDER_API_KEY_ENV_{suf}={json.dumps(binding['api_key_env'])}")
    lines.append(f"export {binding['api_key_env']}={json.dumps(binding['api_key'] or '')}")
# Shared fallback key env (first agent), same as portal runner.
lines.append(f"export {first['api_key_env']}={json.dumps(first['api_key'] or '')}")
out.write_text("\n".join(lines) + "\n", encoding="utf-8")
PY
# shellcheck disable=SC1090
. "$TMP"
rm -f "$TMP"
