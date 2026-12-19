# bsl-language-server MCP contract (1c-implementer)

After packing BSL under `out/cfe` (or the packed tree path used by this profile), call `bsl-language-server.analyze`.

`srcDir`: absolute path to the packed sources in **this** home. Prefer this home’s tree over a stale `in/bsl-lint.json` from another task.
