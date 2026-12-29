skill "workspace" {
  policy: "Read in/docs and plan; write features under out/ only."
  allowed_tools: ["home.list", "home.read", "home.write", "home.run"]
}

skill "vanessa_docs" {
  policy: "Public Vanessa Automation step snapshot is under in/docs/. Read it before writing Gherkin. Do not invent step phrases. File search is local_tools.search_in_files; local_tools.search_docs is the same call."
  allowed_tools: ["home.list", "home.read", "local_tools.read_file", "local_tools.search_in_files"]
}

skill "code_index" {
  policy: "Read/search CF dump for navigation and form names already frozen in agreements. Every call must pass repo=cf. Read in/code-index-contract.md. find_symbol needs name. Do not repeat it. Next call is read_file(path, line_start, line_end) or get_form_handlers. Do not call code-index.search or code-index.get_file. Do not invent symbols. Fallback file search is local_tools.search_in_files (alias local_tools.search_docs). workspace.skip_dirs already skips .code-index; do not pass include_dirs for .code-index."
  allowed_tools: ["code-index.find_symbol", "code-index.list_files", "code-index.grep_code", "code-index.grep_body", "code-index.read_file", "code-index.get_file_summary", "code-index.get_object_structure", "code-index.get_form_handlers", "code-index.search_terms"]
}

skill "local_research" {
  policy: "Fallback research over the product CF workspace via local_tools.search_in_files (alias local_tools.search_docs). Default kind is string. workspace.skip_dirs already skips .code-index; do not pass include_dirs for .code-index."
  allowed_tools: ["local_tools.search_in_files", "local_tools.read_file"]
}

skill "web_search" {
  policy: "Supplement in/docs/ only. Public Vanessa Automation URLs. Cite them. Never invent results. Never use ITS."
  allowed_tools: ["searxng.searxng_web_search", "searxng.searxng_search_suggestions", "searxng.searxng_instance_info", "searxng.web_url_read"]
}

skill "service-admin" {
  policy: "Optional remote admin of this job only. Read this skill with profile.read_skill. Copy the script into out/tools/ with home.write from the skill companion or in/service-admin.txt. Run with home.run program python on a home-relative path. Subcommands: status, log, health, reindex. Do not pass or print the token. Do not call any other admin URL."
  allowed_tools: ["home.list", "home.read", "home.run"]
}