skill "workspace" {
  policy: "Read plan inputs. Write sources only under out/, including out/coder_memory.md. One home.write per turn: either out/coder_memory.md or one file under out/. Short reports use arguments.content. BSL and XML use body raw and a <<<FILE block after the JSON object. Do not write the home root or notes/. Copy skill scripts into out/tools/ then home.run program python on a home-relative path. Do not run scripts from the skill folder. Forbidden: python -c one-liners that scrape Form.xml/Configuration.xml — use form-info/form-validate. Pass the granted CF dump path as a script argument. Do not git commit or push. Do not install packages."
  allowed_tools: ["home.list", "home.read", "home.write", "home.run"]
}

skill "platform_help" {
  policy: "REQUIRED before writing BSL or extension directives: call sntx_sem.search_bsl_syntax or sntx_sem.search_help at least once, then get_topic if needed. get_topic argument is topic_id, copied from the search hit id. Read skill sntx-sem / sntx-sem-contract.md. After two timeouts stop. Do not invent platform syntax or directive semantics."
  allowed_tools: ["sntx_sem.search_help", "sntx_sem.search_bsl_syntax", "sntx_sem.get_topic", "sntx_sem.find_examples"]
}

skill "code_index" {
  policy: "Search the CF dump via MCP code-index. Read profile code-index-contract.md (and in/code-index-contract.md if present). Every call passes repo=cf. find_symbol needs name and returns file_path plus line_start/line_end. Do not repeat the same find_symbol and do not search a very common name. Next call is read_file with that path and 1-based line range, or get_form_handlers when the hint is about form handlers. owner_full_name and form_name come from file_path, not from the example name inside the hint. Prefer get_form_handlers and read_file. grep_code and grep_body take a named pattern or regex. get_object_structure needs full_name like AccumulationRegister.ТоварыНаСкладах. Do not call code-index.search or code-index.get_file. Do not page metadata XML. Do not call code-index until out/coder_memory.md has inputs_read: yes. Fallback file search is local_tools.search_in_files (alias local_tools.search_docs). workspace.skip_dirs already skips .code-index; do not pass include_dirs for .code-index."
  allowed_tools: ["code-index.find_symbol", "code-index.list_files", "code-index.grep_code", "code-index.grep_body", "code-index.read_file", "code-index.get_file_summary", "code-index.get_object_structure", "code-index.get_form_handlers", "code-index.search_terms"]
}

skill "code-index" {
  policy: "Same as code_index. profile.read_skill name code-index for the MCP guide. No python script."
  allowed_tools: ["code-index.find_symbol", "code-index.list_files", "code-index.grep_code", "code-index.grep_body", "code-index.read_file", "code-index.get_file_summary", "code-index.get_object_structure", "code-index.get_form_handlers", "code-index.search_terms"]
}

skill "sntx-sem" {
  policy: "MCP sntx_sem guide. profile.read_skill name sntx-sem. No python script. Circuit-break after two timeouts."
  allowed_tools: ["sntx_sem.search_help", "sntx_sem.search_bsl_syntax", "sntx_sem.get_topic", "sntx_sem.find_examples"]
}

skill "bsl_lint" {
  policy: "REQUIRED after writing BSL under out/src: call bsl-language-server.analyze with absolute srcDir of THIS home out/src (no \\?\). See bsl-ls-contract.md. Use in/bsl-lint.json only if its srcDir is under this home and ends with out/src; ignore stale paths from other tasks. Fix diagnostics before done=true."
  allowed_tools: ["bsl-language-server.analyze", "bsl-language-server.version", "bsl_language_server.analyze", "bsl_language_server.version"]
}

skill "bsl-language-server" {
  policy: "Same as bsl_lint. profile.read_skill name bsl-language-server. No python script."
  allowed_tools: ["bsl-language-server.analyze", "bsl-language-server.version", "bsl_language_server.analyze", "bsl_language_server.version"]
}

skill "local_research" {
  policy: "Use code-index for the configuration. Do not page metadata XML. If a CF string search is needed, use local_tools.search_in_files (alias local_tools.search_docs). workspace.skip_dirs already skips .code-index; do not pass include_dirs for .code-index. Skill instructions come from profile.read_skill. Copy companion scripts into out/tools/ and run with home.run. Do not run scripts from the skill folder."
  allowed_tools: ["home.read", "home.run"]
}

skill "cf-edit" {
  policy: "Read this skill with profile.read_skill. Copy the companion .py into out/tools/ with home.write. Run with home.run program python on a home-relative path. Do not run scripts from the skill folder. Write results only under out/."
  allowed_tools: ["home.list", "home.read", "home.write", "home.run"]
}

skill "cf-init" {
  policy: "Read this skill with profile.read_skill. Copy the companion .py into out/tools/ with home.write. Run with home.run program python on a home-relative path. Do not run scripts from the skill folder. Write results only under out/."
  allowed_tools: ["home.list", "home.read", "home.write", "home.run"]
}

skill "cf-validate" {
  policy: "Read this skill with profile.read_skill. Copy the companion .py into out/tools/ with home.write. Run with home.run program python on a home-relative path. Do not run scripts from the skill folder. Write results only under out/."
  allowed_tools: ["home.list", "home.read", "home.write", "home.run"]
}

skill "cfe-borrow" {
  policy: "Read this skill with profile.read_skill then copy scripts/cfe-borrow.py to out/tools/. Run out/tools/cfe-borrow.py with home.run program python and -ConfigPath from the contract. Do NOT pass -BorrowMainAttribute when only adding form attributes/tables (script strips xr:DataPath/ChoiceParameterLinks so Designer can load). Pass -BorrowMainAttribute only to add object attributes onto the form. The script clears the form module: read Module.bsl first and write it back afterwards. Then one form-edit for attributes/table and elementEvents together. After form-edit, cfe-borrow Catalog/Enum types printed by form-edit if not already adopted. Do not re-borrow the same form in a loop. done=true only when BaseForm+ObjectBelonging=Adopted AND agreed handlers exist in Form.xml Events and Module.bsl AND cfe-validate has 0 errors."
  allowed_tools: ["home.list", "home.read", "home.write", "home.run"]
}

skill "cfe-init" {
  policy: "REQUIRED first CFE write. Read this skill with profile.read_skill. Copy scripts/cfe-init.py to out/tools/. Run with home.run program python, -OutputDir this home out/src, and -ConfigPath from in/code-index-contract.md (mandatory — copies dump format version from the CF). Write results only under out/."
  allowed_tools: ["home.list", "home.read", "home.write", "home.run"]
}

skill "cfe-patch-method" {
  policy: "Read this skill with profile.read_skill. Copy the companion .py into out/tools/ with home.write. Run with home.run program python on a home-relative path. Do not run scripts from the skill folder. Write results only under out/."
  allowed_tools: ["home.list", "home.read", "home.write", "home.run"]
}

skill "cfe-diff" {
  policy: "Optional after cfe-validate for kind=cfe: Mode A vs CF ConfigPath. Read this skill with profile.read_skill. Copy the companion .py into out/tools/. Run with home.run program python on a home-relative path. Write results only under out/. Do not treat extra borrowed pictures/enums as a reason to rewrite the dump."
  allowed_tools: ["home.list", "home.read", "home.write", "home.run"]
}

skill "cfe-validate" {
  policy: "REQUIRED for kind=cfe after out/src is complete and before code-report/done=true. Read this skill with profile.read_skill. Copy scripts/cfe-validate.py to out/tools/. Run with home.run program python on this home out/src. Write results only under out/. Do not skip for 1c-implementer."
  allowed_tools: ["home.list", "home.read", "home.write", "home.run"]
}

skill "form-add" {
  policy: "Read this skill with profile.read_skill. Copy the companion .py into out/tools/ with home.write. Run with home.run program python on a home-relative path. Do not run scripts from the skill folder. Write results only under out/."
  allowed_tools: ["home.list", "home.read", "home.write", "home.run"]
}

skill "form-compile" {
  policy: "Read this skill with profile.read_skill. Copy the companion .py into out/tools/ with home.write. Run with home.run program python on a home-relative path. Do not run scripts from the skill folder. Write results only under out/."
  allowed_tools: ["home.list", "home.read", "home.write", "home.run"]
}

skill "form-edit" {
  policy: "Read this skill with profile.read_skill then copy scripts/form-edit.py to out/tools/. Prefer the CFE ValueTable+OnActivateRow JSON example in the skill. into/after are top-level; table columns use children+labelField; wire existing CF lists via elementEvents+callType. Run out/tools/form-edit.py via home.run. One corrected JSON retry max — no Form.xml python -c scrapers. Write JSON and results only under out/."
  allowed_tools: ["home.list", "home.read", "home.write", "home.run"]
}

skill "form-info" {
  policy: "Use form-info instead of reading or scraping Form.xml. profile.read_skill then copy scripts/form-info.py to out/tools/. home.run that home-relative path with -FormPath under out/src. Confirm table placement and Events after form-edit."
  allowed_tools: ["home.list", "home.read", "home.write", "home.run"]
}

skill "form-patterns" {
  policy: "Read this skill with profile.read_skill. Copy the companion .py into out/tools/ with home.write. Run with home.run program python on a home-relative path. Do not run scripts from the skill folder. Write results only under out/."
  allowed_tools: ["home.list", "home.read", "home.write", "home.run"]
}

skill "form-remove" {
  policy: "Read this skill with profile.read_skill. Copy the companion .py into out/tools/ with home.write. Run with home.run program python on a home-relative path. Do not run scripts from the skill folder. Write results only under out/."
  allowed_tools: ["home.list", "home.read", "home.write", "home.run"]
}

skill "form-validate" {
  policy: "REQUIRED for kind=cfe after form-edit/Module.bsl and before code-report/done=true. Read this skill with profile.read_skill. Copy scripts/form-validate.py to out/tools/. Run with home.run program python on each borrowed or edited Form.xml under out/src. Write results only under out/."
  allowed_tools: ["home.list", "home.read", "home.write", "home.run"]
}

skill "meta-compile" {
  policy: "Read this skill with profile.read_skill. Copy the companion .py into out/tools/ with home.write. Run with home.run program python on a home-relative path. Do not run scripts from the skill folder. Write results only under out/."
  allowed_tools: ["home.list", "home.read", "home.write", "home.run"]
}

skill "meta-edit" {
  policy: "Read this skill with profile.read_skill. Copy the companion .py into out/tools/ with home.write. Run with home.run program python on a home-relative path. Do not run scripts from the skill folder. Write results only under out/."
  allowed_tools: ["home.list", "home.read", "home.write", "home.run"]
}

skill "meta-info" {
  policy: "Read this skill with profile.read_skill. Copy the companion .py into out/tools/ with home.write. Run with home.run program python on a home-relative path. Do not run scripts from the skill folder. Write results only under out/."
  allowed_tools: ["home.list", "home.read", "home.write", "home.run"]
}

skill "help-add" {
  policy: "Read this skill with profile.read_skill. Copy the companion .py into out/tools/ with home.write. Run with home.run program python on a home-relative path. Do not run scripts from the skill folder. Write results only under out/."
  allowed_tools: ["home.list", "home.read", "home.write", "home.run"]
}

skill "interface-edit" {
  policy: "Read this skill with profile.read_skill. Copy the companion .py into out/tools/ with home.write. Run with home.run program python on a home-relative path. Do not run scripts from the skill folder. Write results only under out/."
  allowed_tools: ["home.list", "home.read", "home.write", "home.run"]
}

skill "interface-validate" {
  policy: "Read this skill with profile.read_skill. Copy the companion .py into out/tools/ with home.write. Run with home.run program python on a home-relative path. Do not run scripts from the skill folder. Write results only under out/."
  allowed_tools: ["home.list", "home.read", "home.write", "home.run"]
}

skill "epf-init" {
  policy: "Read this skill with profile.read_skill. Copy the companion .py into out/tools/ with home.write. Run with home.run program python on a home-relative path. Do not run scripts from the skill folder. Write results only under out/."
  allowed_tools: ["home.list", "home.read", "home.write", "home.run"]
}

skill "epf-add-form" {
  policy: "Read this skill with profile.read_skill. Copy the companion .py into out/tools/ with home.write. Run with home.run program python on a home-relative path. Do not run scripts from the skill folder. Write results only under out/."
  allowed_tools: ["home.list", "home.read", "home.write", "home.run"]
}

skill "epf-bsp-init" {
  policy: "Read this skill with profile.read_skill. Copy the companion .py into out/tools/ with home.write. Run with home.run program python on a home-relative path. Do not run scripts from the skill folder. Write results only under out/."
  allowed_tools: ["home.list", "home.read", "home.write", "home.run"]
}

skill "epf-bsp-add-command" {
  policy: "Read this skill with profile.read_skill. Copy the companion .py into out/tools/ with home.write. Run with home.run program python on a home-relative path. Do not run scripts from the skill folder. Write results only under out/."
  allowed_tools: ["home.list", "home.read", "home.write", "home.run"]
}

skill "epf-build" {
  policy: "Read this skill with profile.read_skill. Copy the companion .py into out/tools/ with home.write. Run with home.run program python on a home-relative path. Do not run scripts from the skill folder. Write results only under out/."
  allowed_tools: ["home.list", "home.read", "home.write", "home.run"]
}

skill "epf-dump" {
  policy: "Read this skill with profile.read_skill. Copy the companion .py into out/tools/ with home.write. Run with home.run program python on a home-relative path. Do not run scripts from the skill folder. Write results only under out/."
  allowed_tools: ["home.list", "home.read", "home.write", "home.run"]
}

skill "epf-validate" {
  policy: "Read this skill with profile.read_skill. Copy the companion .py into out/tools/ with home.write. Run with home.run program python on a home-relative path. Do not run scripts from the skill folder. Write results only under out/."
  allowed_tools: ["home.list", "home.read", "home.write", "home.run"]
}

skill "erf-init" {
  policy: "Read this skill with profile.read_skill. Copy the companion .py into out/tools/ with home.write. Run with home.run program python on a home-relative path. Do not run scripts from the skill folder. Write results only under out/."
  allowed_tools: ["home.list", "home.read", "home.write", "home.run"]
}

skill "erf-build" {
  policy: "Read this skill with profile.read_skill. Copy the companion .py into out/tools/ with home.write. Run with home.run program python on a home-relative path. Do not run scripts from the skill folder. Write results only under out/."
  allowed_tools: ["home.list", "home.read", "home.write", "home.run"]
}

skill "erf-dump" {
  policy: "Read this skill with profile.read_skill. Copy the companion .py into out/tools/ with home.write. Run with home.run program python on a home-relative path. Do not run scripts from the skill folder. Write results only under out/."
  allowed_tools: ["home.list", "home.read", "home.write", "home.run"]
}

skill "erf-validate" {
  policy: "Read this skill with profile.read_skill. Copy the companion .py into out/tools/ with home.write. Run with home.run program python on a home-relative path. Do not run scripts from the skill folder. Write results only under out/."
  allowed_tools: ["home.list", "home.read", "home.write", "home.run"]
}

skill "odata" {
  policy: "Read this skill with profile.read_skill. Copy the companion .py into out/tools/ with home.write. Run with home.run program python on a home-relative path. Do not run scripts from the skill folder. Write results only under out/."
  allowed_tools: ["home.list", "home.read", "home.write", "home.run"]
}

skill "service-admin" {
  policy: "Optional remote admin of this job only. Read this skill with profile.read_skill. Copy the script into out/tools/ with home.write from the skill companion or in/service-admin.txt. Run with home.run program python on a home-relative path. Subcommands: status, log, health, reindex. Do not pass or print the token. Do not call any other admin URL."
  allowed_tools: ["home.list", "home.read", "home.run"]
}
