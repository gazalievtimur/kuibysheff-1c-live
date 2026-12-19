# Vanessa on ubuntu-laptop

## Installed

| Component | Location |
|---|---|
| OneScript 2.2.0 | `/home/aidev/.local/share/oscript` |
| opm / oscript / vrunner | `~/.local/bin` wrappers + `~/.local/share/oscript/bin` |
| vanessa-runner 2.6.1 | `~/.local/share/oscript/lib/vanessa-runner` |
| vanessa-automation-single.epf | `~/.local/share/oscript/lib/vanessa-automation-single/` |
| Project | `/home/aidev/vanessa-ut11` |
| UT file IB | `/home/aidev/1c-bases/ut11` (user `Администратор`, без пароля) |

Pinned runner **2.6.1** (hub latest needs OneScript ≥2.2.1; GitHub latest is still 2.2.0).
CLI is `vrunner run` (not `run enterprise` — that is Runner 3).

## Run

```bash
export PATH="$HOME/.local/share/oscript/bin:$HOME/.local/bin:$PATH"
cd /home/aidev/vanessa-ut11
FORCE_XVFB=1 ./run-vanessa.sh
```

## Local patches / caveats

1. **v8runner** (`lib/vanessa-runner/oscript_modules/v8runner/src/v8runner.os`): commented out
   `/DisableStartupDialogs`. With that flag, UT demo exits immediately on
   «Цифровая подпись конфигурации неверна». Re-apply after `opm update vanessa-runner`
   via `harness/notes/_patch_v8runner_dialogs.py`.
2. **Thick client / Designer**: no license in `/var/1C/licenses` → cannot open Configurator
   to clear mobile signature or set «Не выполнять проверку подписи».
3. **Vanessa-ADD** not installed (not needed for Automation UI via `vrunner run`).
4. First green smoke may need UI dismiss of signature dialog (xdotool) and/or software license
   for thick TestManager; thin client stays up after the v8runner patch.
