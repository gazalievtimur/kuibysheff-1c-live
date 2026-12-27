skill "workspace" {
  policy: "Read in/docs and plan; write tests under out/ only."
  allowed_tools: ["home.list", "home.read", "home.write", "home.run"]
}

skill "yaxunit_docs" {
  policy: "Public YAxUnit snapshot is under in/docs/. Read it before writing tests. Do not invent API."
  allowed_tools: ["home.list", "home.read", "local_tools.read_file", "local_tools.search_docs"]
}

skill "platform_help" {
  policy: "REQUIRED before writing BSL assertions that touch platform APIs (documents, write, refuse): call sntx_sem.search_bsl_syntax or sntx_sem.search_help at least once. Prefer get_topic on the best hit. Do not invent BSL."
  allowed_tools: ["sntx_sem.search_help", "sntx_sem.search_bsl_syntax", "sntx_sem.get_topic", "sntx_sem.find_examples"]
}

skill "code_index" {
  policy: "Read/search CF dump to know objects under test. Every call must pass repo=cf. Read in/code-index-contract.md. find_symbol needs name. Do not repeat it. Next call is read_file(path, line_start, line_end) or get_form_handlers. The object name inside a hint is an example; take owner_full_name and form_name from file_path. Do not call code-index.search or code-index.get_file. Do not invent symbols."
  allowed_tools: ["code-index.find_symbol", "code-index.list_files", "code-index.grep_code", "code-index.grep_body", "code-index.read_file", "code-index.get_file_summary", "code-index.get_object_structure", "code-index.get_form_handlers", "code-index.search_terms"]
}

skill "bsl_lint" {
  policy: "REQUIRED after writing YAxUnit BSL: call bsl-language-server.analyze with absolute srcDir from in/bsl-lint.json. Fix errors before done=true. Tests are BSL too. After the file is known, document_symbols / hover / definition / find_references may confirm a symbol."
  allowed_tools: ["bsl-language-server.analyze", "bsl-language-server.version", "bsl-language-server.document_symbols", "bsl-language-server.hover", "bsl-language-server.definition", "bsl-language-server.find_references", "bsl_language_server.analyze", "bsl_language_server.version", "bsl_language_server.document_symbols", "bsl_language_server.hover", "bsl_language_server.definition", "bsl_language_server.find_references"]
}

skill "bsl-language-server" {
  policy: "Same as bsl_lint. profile.read_skill name bsl-language-server. No python script."
  allowed_tools: ["bsl-language-server.analyze", "bsl-language-server.version", "bsl-language-server.document_symbols", "bsl-language-server.hover", "bsl-language-server.definition", "bsl-language-server.find_references", "bsl_language_server.analyze", "bsl_language_server.version", "bsl_language_server.document_symbols", "bsl_language_server.hover", "bsl_language_server.definition", "bsl_language_server.find_references"]
}

skill "local_research" {
  policy: "Fallback research over the product CF workspace via local_tools."
  allowed_tools: ["local_tools.search_docs", "local_tools.read_file"]
}

skill "web_search" {
  policy: "Supplement in/docs/ only. Public YAxUnit URLs. Cite them. Never invent results. Never use ITS."
  allowed_tools: ["searxng.searxng_web_search", "searxng.searxng_search_suggestions", "searxng.searxng_instance_info", "searxng.web_url_read"]
}

skill "service-admin" {
  policy: "Optional remote admin of this job only. Read this skill with profile.read_skill. Copy the script into out/tools/ with home.write from the skill companion or in/service-admin.txt. Run with home.run program python on a home-relative path. Subcommands: status, log, health, reindex. Do not pass or print the token. Do not call any other admin URL."
  allowed_tools: ["home.list", "home.read", "home.run"]
}