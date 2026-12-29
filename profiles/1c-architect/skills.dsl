skill "workspace" {
  policy: "List and read in/ and out/ only. Never list the home root. One home.write per turn, paths under out/. Copy skill scripts into out/tools/ then home.run program python on a home-relative path. Do not run scripts from the skill folder. Do not write out/src."
  allowed_tools: ["home.list", "home.read", "home.write", "home.run"]
}

skill "code_index" {
  policy: "Confirm structures and sample patterns. Always pass repo=cf. Prefer get_object_structure, find_symbol, read_file with line range, get_form_handlers, grep_code with named pattern. Do not call search or get_file. daemon_offline means stop using this skill. If a CF string search is needed, use local_tools.search_in_files (alias local_tools.search_docs). workspace.skip_dirs already skips .code-index; do not pass include_dirs for .code-index."
  allowed_tools: ["code-index.find_symbol", "code-index.list_files", "code-index.get_object_structure", "code-index.get_file_summary", "code-index.read_file", "code-index.get_form_handlers", "code-index.grep_code", "code-index.grep_body", "code-index.search_terms"]
}

skill "sntx_sem" {
  policy: "Optional 1-2 lookups to confirm syntax of the already chosen pattern. After two timeouts stop calling. See sntx-sem-contract.md."
  allowed_tools: ["sntx_sem.search_bsl_syntax", "sntx_sem.search_help", "sntx_sem.get_topic"]
}

skill "web_search" {
  policy: "Optional standards lookup only. Prefer v8std.ru/std/<n> or ITS v8std. Cite standard ID. A hit without #std/ITS id is not binding and must not become a requirement."
  allowed_tools: ["searxng.searxng_web_search", "searxng.searxng_search_suggestions", "searxng.searxng_instance_info", "searxng.web_url_read"]
}

skill "meta-info" {
  policy: "Read this skill with profile.read_skill. Copy the companion .py into out/tools/ with home.write. Run with home.run program python on a home-relative path. Do not invent field names."
  allowed_tools: ["home.list", "home.read", "home.run"]
}

skill "form-info" {
  policy: "Read this skill with profile.read_skill. Copy the companion .py into out/tools/ with home.write. Run with home.run program python on a home-relative path. Do not invent element names."
  allowed_tools: ["home.list", "home.read", "home.run"]
}

skill "cf-info" {
  policy: "Read this skill with profile.read_skill. Copy the companion .py into out/tools/ with home.write. Run with home.run program python on a home-relative path."
  allowed_tools: ["home.list", "home.read", "home.run"]
}

skill "form-patterns" {
  policy: "Optional reference for form layout patterns. Read with profile.read_skill. Do not invent control names."
  allowed_tools: ["home.list", "home.read", "home.run"]
}

skill "cfe-diff" {
  policy: "Optional read-only comparison guidance. Read with profile.read_skill. Architect does not build CFE dumps."
  allowed_tools: ["home.list", "home.read", "home.run"]
}

skill "service-admin" {
  policy: "Optional remote admin of this job only. Read this skill with profile.read_skill. Copy the script into out/tools/ with home.write from the skill companion or in/service-admin.txt. Run with home.run program python on a home-relative path. Subcommands: status, log, health, reindex. Do not pass or print the token. Do not call any other admin URL."
  allowed_tools: ["home.list", "home.read", "home.run"]
}
