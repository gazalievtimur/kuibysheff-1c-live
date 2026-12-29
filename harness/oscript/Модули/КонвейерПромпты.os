// Промпты стадий kbshff run.

Функция ДляСтадии(Стадия, ProductId, Ожидание, ВидАртефакта = "cfe", ЕстьБриф = Ложь) Экспорт
	Если Ожидание = Неопределено Тогда
		Ожидание = Новый Соответствие;
	КонецЕсли;
	Вид = НРег(СокрЛП(Строка(ВидАртефакта)));
	Если Вид <> "epf" И Вид <> "erf" Тогда
		Вид = "cfe";
	КонецЕсли;
	Yax = JsonУтилиты.ПолучитьПоле(Ожидание, "yaxunit");
	ПроцедураИмя = СокрЛП(Строка(JsonУтилиты.ПолучитьПоле(Yax, "procedure", "")));
	Если Стадия = "vanessa" Тогда
		Preamble = "Read in/vanessa-goal.md first (single goal). Then agreements-protocol and agreements.json. Identifiers are literals." + Символы.ПС
			+ "Read in/artifact.json. kind=" + Вид + "." + Символы.ПС
			+ "Honor in/required-deliverables.md. The gate scenario title comes from in/vanessa-goal.md." + Символы.ПС
			+ "If in/handoff.md exists, read it first; otherwise write the gate feature immediately after docs." + Символы.ПС
			+ "File search is local_tools.search_in_files; local_tools.search_docs is the same call. String search over the CF dump skips .code-index via workspace.skip_dirs. Do not pass include_dirs for .code-index." + Символы.ПС;
	Иначе
		Preamble = "Read in/agreements-protocol.md and in/agreements.json first. Identifiers are literals (no synonyms, no renaming)." + Символы.ПС
			+ "Read in/artifact.json. kind=" + Вид + "." + Символы.ПС
			+ "Read in/required-deliverables.md: the orchestrator blocks the next stage until every listed out/ path exists." + Символы.ПС
			+ "If in/handoff.md or in/handoff.json exists, read it first and complete those missing files before anything else." + Символы.ПС
			+ "File search is local_tools.search_in_files; local_tools.search_docs is the same call. String search over the CF dump skips .code-index via workspace.skip_dirs. Do not pass include_dirs for .code-index." + Символы.ПС
			+ "If a previous stage omitted a file you need, do not invent it. Write out/handoff.json "
			+ "(schema kuibysheff-handoff-v1, from=this stage, to=target stage, items:[{path,why}], message) "
			+ "and still write your own out/ deliverables. The orchestrator re-runs `to`." + Символы.ПС;
	КонецЕсли;
	GateLine = "";
	Если ЗначениеЗаполнено(ПроцедураИмя) Тогда
		GateLine = "Write the functional test procedure " + ПроцедураИмя + " (exact name). The run checks behavior, not source substrings." + Символы.ПС;
	КонецЕсли;
	Если Стадия = "analyst" Тогда
		Возврат Preamble + ТекстАналитика(Вид, ProductId, ПроцедураИмя) + "Return JSON only on every turn.";
	ИначеЕсли Стадия = "architect" Тогда
		Возврат Preamble + ТекстАрхитектора(Вид) + "Return JSON only on every turn.";
	ИначеЕсли Стадия = "review" Тогда
		Возврат Preamble + ТекстРевью() + "Return JSON only on every turn.";
	ИначеЕсли Стадия = "vanessa" Тогда
		Если ЕстьБриф Тогда
			Возврат ТекстVanessa(Истина) + "Return JSON only on every turn.";
		КонецЕсли;
		Возврат Preamble + ТекстVanessa(Ложь) + "Return JSON only on every turn.";
	ИначеЕсли Стадия = "yaxunit" Тогда
		Возврат Preamble
			+ "Write YAxUnit tests for the approved plan. Read in/docs/ first "
			+ "(public YAxUnit snapshot). Read in/prd.md, in/tasks.md, in/cfe-scope.md. "
			+ "Before platform BSL in tests, call sntx_sem.search_bsl_syntax or search_help. "
			+ "After writing tests, call bsl-language-server.analyze with srcDir from "
			+ "in/bsl-lint.json (absolute paths). "
			+ "Do not implement the feature. Tests must fail on the baseline CF. "
			+ "Test server code and data only (ДобавитьСерверныйТест, ЮТест.ОжидаетЧто on the method result). "
			+ "No form or UI tests: do not call ОткрытьФорму, do not assert form items, the current row, or smoke form opening. "
			+ "For balances, call the server function from agreements and assert the value table. "
			+ "Read in/code-index-contract.md. code-index repo=cf. Call only tools from Available MCP tools. Do not repeat find_symbol. "
			+ "Do not call code-index.search or get_file." + Символы.ПС
			+ GateLine
			+ "Write out/tests/, out/cfe-tests/, test-report.md (cite docs URLs + verification table), "
			+ "manifest.json (apply_mode=none). Return JSON only on every turn.";
	ИначеЕсли Стадия = "coder" Тогда
		Если ЕстьБриф Тогда
			Возврат ТекстКодера(Вид, Истина) + "Return JSON only on every turn.";
		КонецЕсли;
		Возврат Preamble + ТекстКодера(Вид, Ложь) + "Return JSON only on every turn.";
	Иначе
		Возврат Preamble + ТекстСборщика(Вид) + "Return JSON only on every turn.";
	КонецЕсли;
КонецФункции

Функция ТекстАналитика(Вид, ProductId, ПроцедураИмя)
	Если ЗначениеЗаполнено(ПроцедураИмя) Тогда
		Extra = "Write out/agreements.md first (verbatim identifiers from in/agreements.json). Repeat the gate procedure in tasks.md." + Символы.ПС
			+ " Gate procedure: " + ПроцедураИмя + "." + Символы.ПС;
	Иначе
		Extra = "expect is empty: that is not blocked. Do not rewrite in/task_brief.md. "
			+ "Confirm object and form with conf_doc.conf_doc_list_objects (q is a name substring) then conf_doc_get_object (object_type, name), and one code-index call from Available MCP tools. Read in/code-index-contract.md. "
			+ "conf_doc_search is allowed; the vector index exists. "
			+ "If code-index returns daemon_offline, ignore it and finish from conf_doc. "
			+ "Do not call sntx_sem. Language semantics are out of scope. "
			+ "There is no code-index.search or code-index.get_file tool: a denial is not an offline index, do not switch to reading the CF tree file by file. "
			+ "Object and form names in agreements.md must be copied from a conf_doc_list_objects or conf_doc_get_object result. Never invent a metadata name. "
			+ "The first home.write is out/agreements.md, only after that confirmation, no later than iteration 8. "
			+ "After out/agreements.md exists, do not call conf_doc_list_objects, conf_doc_search, or find_symbol again. "
			+ "Write the remaining required files one per turn, then done=true. "
			+ "Choose the gate test procedure name yourself and write it in agreements.md. Repeat that name in tasks.md." + Символы.ПС;
	КонецЕсли;
	Общее = "Read in/task_brief.md and in/product.json. "
		+ "Configuration objects, forms, registers and metadata: conf_doc.conf_doc_list_objects (q is a name substring) then conf_doc.conf_doc_get_object (object_type and name). "
		+ "conf_doc_search is allowed; the vector index exists. "
		+ "Read in/code-index-contract.md. code-index repo=cf. Call only tools from Available MCP tools. "
		+ "Do not repeat the same find_symbol. Do not call code-index.search or code-index.get_file. Do not walk the CF tree file by file. "
		+ "Do not call sntx_sem. Language semantics are out of scope for this stage." + Символы.ПС
		+ Extra
		+ "Write at most ONE file per turn (home.write once). Never batch multiple "
		+ "plan files in a single JSON response — large replies fail to parse." + Символы.ПС;
	Если Вид = "cfe" Тогда
		Возврат "Подготовь утверждаемый план доработки в расширении для product=" + ProductId + "." + Символы.ПС
			+ Общее
			+ "Write prd.md, architecture.md, tasks.md (labels bsl|metadata|cfe_packaging), "
			+ "cfe-scope.md, workflow-state.md (verification table), "
			+ "manifest.json (apply_mode=none)." + Символы.ПС
			+ "Finish required deliverables (cfe-scope.md, manifest.json) before optional notes." + Символы.ПС;
	КонецЕсли;
	Область = ?(Вид = "epf", "внешней обработки", "внешнего отчёта");
	Файл = ?(Вид = "epf", "epf-scope.md", "erf-scope.md");
	Возврат "Подготовь утверждаемый план " + Область + " (не расширения конфигурации) для product=" + ProductId + "." + Символы.ПС
		+ Общее
		+ "Write prd.md, architecture.md, tasks.md (labels bsl|metadata|packaging), "
		+ Файл + ", workflow-state.md (verification table), "
		+ "manifest.json (apply_mode=none)." + Символы.ПС
		+ Файл + " names the external object, its forms and modules. No borrows, no &Вместо, no &ИзменениеИКонтроль." + Символы.ПС
		+ "Do not write cfe-scope.md. Do not plan a configuration extension." + Символы.ПС
		+ "Finish required deliverables (" + Файл + ", manifest.json) before optional notes." + Символы.ПС;
КонецФункции

Функция ТекстПамятиКодера()
	Возврат "Keep coder_memory.md at out/coder_memory.md, not in the home root. "
		+ "If the file is absent, do not home.read it: read in/agreements-protocol.md, in/code-index-contract.md, in/agreements.json, in/agreements.md, in/tasks.md, in/artifact.json and in/tests/ once, "
		+ "then home.write out/coder_memory.md before iteration 3 with sections Status, Contract, Facts, Next, Stopped and inputs_read: yes. "
		+ "Facts holds the last code-index hit (file_path, line_start, line_end, procedure name). Next is not another find_symbol. "
		+ "If the file exists but its text is not in this turn, the only tool call is home.read of out/coder_memory.md. Do not open the plan in/ files again. "
		+ "While inputs_read is yes, do not read those plan in/ files again. Do not call code-index until inputs_read is yes. "
		+ "A memory update is the one home.write of that turn. Record Facts before the first out/src write. "
		+ "One home.write per turn: either out/coder_memory.md or one other file under out/. Never batch several files in one JSON response. "
		+ "Write the first out/src file by iteration 12. "
		+ "Copy the test's called module and method into Contract verbatim and implement that call. "
		+ "Query existing balances. Do not post documents or write registers to fabricate stock. "
		+ "If the test requires an effect that is neither in tasks.md nor produced by the test's own data, set phase blocked, leave out/src empty, and write the blocked report. "
		+ "CF lookup is code-index only, always repo=cf. Read in/code-index-contract.md. "
		+ "Call only tools from Available MCP tools. Do not repeat the same find_symbol. "
		+ "denied means the tool is absent; do not call it again. "
		+ "Do not call code-index.search or code-index.get_file. Do not page metadata XML with local_tools. "
		+ "If a CF string search is needed, use local_tools.search_in_files (alias local_tools.search_docs). Do not pass include_dirs for .code-index. "
		+ "Do not point home.run rg or python at the configuration tree. "
		+ "For home.run python: use SNTX_SEM_PYTHON venv (import lxml must work). "
		+ "If 'No module named lxml' or pip/ensurepip fails twice on validate scripts, stop: done=false, "
		+ "write out/coder_memory.md with Stopped=lxml-env, do not loop install or re-read skills. "
		+ "sntx_sem.get_topic takes topic_id from the search hit." + Символы.ПС;
КонецФункции

Функция ТекстКодераПоБрифу()
	Возврат "in/coder-brief.md is the only execution order. Read it once. "
		+ "Do not re-derive the plan from in/architecture.md and do not search the configuration for names the brief already gives. "
		+ "Do not call code-index.grep_code, grep_body, or find_symbol. "
		+ "File search is local_tools.search_in_files; local_tools.search_docs is the same call. Do not pass include_dirs for .code-index. "
		+ "One home.write per turn, under out/ only. Working memory is out/coder_memory.md, written once, then follow the brief. "
		+ "A form Module.bsl that borrow left empty is not finished: the next write is that module. "
		+ "One sntx_sem search before the first BSL write is enough; after two timeouts, continue. "
		+ "Then code-report.md, files-index.md, manifest.json (apply_mode=none), and done=true. "
		+ "Do not run Designer, ibcmd, or BuildCfe." + Символы.ПС;
КонецФункции

Функция ТекстКодера(Вид, ЕстьБриф = Ложь)
	Если ЕстьБриф Тогда
		Возврат ТекстКодераПоБрифу();
	КонецЕсли;
	Память = ТекстПамятиКодера();
	Если Вид = "cfe" Тогда
		Возврат "Implement approved bsl/metadata steps from in/tasks.md into out/src/ as a CFE dump." + Символы.ПС
			+ Память
			+ "If in/coder-brief.md exists, treat it as the primary contract; do not spend turns on exploratory grep_code/grep_body after the target module is known." + Символы.ПС
			+ "If in/architect-code-review.md has Must fix, apply only those edits to existing out/src." + Символы.ПС
			+ "Follow architecture binding. Do not run Designer, ibcmd, or BuildCfe — the orchestrator compiles out/src." + Символы.ПС
			+ "Before writing BSL/directives, call sntx_sem.search_bsl_syntax or search_help "
			+ "(then get_topic with topic_id). After writing sources, call "
			+ "bsl-language-server.analyze with srcDir from in/bsl-lint.json. "
			+ "Do not rename tests. Skip binary packaging. Write code-report.md "
			+ "(verification table), files-index.md, "
			+ "manifest.json (apply_mode=none)." + Символы.ПС
			+ "Write the first out/src file by iteration 12. Write code-report.md last, after out/src is complete." + Символы.ПС;
	КонецЕсли;
	Куда = ?(Вид = "epf", "external data processor", "external report");
	Возврат "Implement approved bsl/metadata steps from in/tasks.md into out/src/ as ordinary modules of an " + Куда + "." + Символы.ПС
		+ "Do not use &Вместо or &ИзменениеИКонтроль. Do not write extension XML. "
		+ "If in/tests is absent, do not invent tests. "
		+ Память
		+ "Before writing BSL, call sntx_sem.search_bsl_syntax or search_help "
		+ "(then get_topic with topic_id). After writing sources, call "
		+ "bsl-language-server.analyze with srcDir from in/bsl-lint.json. "
		+ "Skip packaging. Write code-report.md "
		+ "(verification table), files-index.md, "
		+ "manifest.json (apply_mode=none)." + Символы.ПС
		+ "Write code-report.md last, after out/src is complete." + Символы.ПС;
КонецФункции

Функция ТекстРетраяHandoff() Экспорт
	Возврат "Read in/handoff.md and in/handoff.json first. Another stage (or scoring) listed missing files. "
		+ "Write only those files (and keep existing out/src). Do not restart from cfe-init. "
		+ "Do not call ibcmd or Designer. Then done=true." + Символы.ПС;
КонецФункции

Функция ТекстРетраяПриёмки(Стадия, ВидАртефакта = "cfe", ЕстьБриф = Ложь) Экспорт
	Вид = НРег(СокрЛП(Строка(ВидАртефакта)));
	Если Вид <> "epf" И Вид <> "erf" Тогда
		Вид = "cfe";
	КонецЕсли;
	Если ЕстьБриф И Стадия = "coder" Тогда
		Возврат "Read in/orchestrator-feedback.md. in/coder-brief.md is still the only execution order. "
			+ "Do not restart discovery. Do not cfe-init again when out/src/Configuration.xml already exists. "
			+ "An empty form Module.bsl is not existing BSL: write the module the brief specifies. "
			+ "Then the reports and done=true. Do not call ibcmd or Designer." + Символы.ПС;
	КонецЕсли;
	Если ЕстьБриф И Стадия = "vanessa" Тогда
		Возврат "Read in/orchestrator-feedback.md. in/vanessa-brief.md is still the execution order. "
			+ "in/vanessa-goal.md keeps the exact scenario title. Do not research the configuration. "
			+ "Write the missing feature text, then done=true." + Символы.ПС;
	КонецЕсли;
	Возврат "Read in/orchestrator-feedback.md first. The orchestrator rejected the previous turn of this stage. "
		+ "Do not treat goal_reached as success until that gate is green. "
		+ ?(Стадия = "coder" И Вид = "cfe",
			"For CFE: produce a loadable dump under out/src including Configuration.xml (cfe-init). Keep existing BSL. Then code-report.md. ",
			"Fix the missing deliverable named in the feedback. ")
		+ "Do not call ibcmd or Designer." + Символы.ПС;
КонецФункции

Функция ТекстРетраяСборки(Стадия, ВидАртефакта = "cfe", КаскадКодера = Ложь) Экспорт
	Вид = НРег(СокрЛП(Строка(ВидАртефакта)));
	Если Вид <> "epf" И Вид <> "erf" Тогда
		Вид = "cfe";
	КонецЕсли;
	Каталог = ?(Вид = "cfe", "cfe", Вид);
	Префикс = "Read in/build-feedback.md first (platform load error). "
		+ "Do not call ibcmd or Designer. "
		+ "Fix the dump so the orchestrator can build the binary." + Символы.ПС;
	Если Стадия = "coder" Тогда
		Возврат Префикс
			+ "Repair out/src only. Do not write out/" + Каталог + "/ packaging trees. "
			+ "The orchestrator (СборкаАртефакта.os) builds the binary from out/src."
			+ Символы.ПС;
	КонецЕсли;
	Возврат Префикс
		+ "Repair out/" + Каталог + "/ so Configuration.xml (or the external root XML) and modules load cleanly. "
		+ "Re-copy or re-pack from in/coder/ as needed. Keep out/cfe-tests/ for cfe." + Символы.ПС;
КонецФункции

Функция ТекстАрхитектора(Вид)
	Возврат "Turn the analyst work order into a binding contract for 1c-coder. "
		+ "Write out/architecture.md with Применённые стандарты and Реализация (binding для кодера), "
		+ "refined out/tasks.md, out/agreements.md, out/manifest.json (apply_mode=none). "
		+ "code-index: only Available MCP tools, always repo=cf. "
		+ "denied by access policy means the tool does not exist on this server — never retry it. "
		+ "After one successful CF lookup, write deliverables; do not grep until the token limit. "
		+ "After the first successful home.write of out/agreements.md do not rewrite it; the next write is architecture.md. "
		+ "Never rewrite because you suspect a placeholder — home.read that path first, and rewrite only if the read shows an empty file or an explicit stub (TODO, …, <placeholder>); otherwise move on. "
		+ "Deadlines: out/agreements.md by iteration 8, out/architecture.md by iteration 12, out/tasks.md plus out/manifest.json and done=true by iteration 16. "
		+ "A missed deadline means write the next required file, not polish the previous one. "
		+ "Do not write out/src. Do not build .cfe. kind=" + Вид + "." + Символы.ПС;
КонецФункции

Функция ТекстРевью()
	Возврат "You are 1c-reviewer. Follow in/review-brief.md. "
		+ "Review implemented BSL against in/architecture.md and in/Module.bsl. "
		+ "Read in/standards.md. Do not search v8std. "
		+ "code-index: at most 2 calls, only if the verdict needs a name absent from the binding. Do not walk the CF catalog. "
		+ "First home.write is out/architect-code-review.md by iteration 8 "
		+ "(Вердикт, Must fix, Should fix, Nit, Обновление binding, Поручение кодеру). "
		+ "If coder omitted a required file (code-report.md, Configuration.xml), also write out/handoff.json to=coder. "
		+ "Then out/manifest.json (apply_mode=none, stage=architect-code-review) and done=true. "
		+ "Do not write a new binding. Do not write out/src. Do not build .cfe." + Символы.ПС;
КонецФункции

Функция ТекстVanessa(ЕстьБриф = Ложь)
	Если ЕстьБриф Тогда
		Возврат "Author-only stage: write Gherkin under out/features/. Do not run 1C. "
			+ "in/vanessa-goal.md is the exact scenario title. in/vanessa-brief.md is the only execution order. "
			+ "Do not research the configuration. Steps only from in/docs/standard-steps.md. "
			+ "First home.write is the gate feature; then vanessa-report.md and manifest.json (apply_mode=none). "
			+ "File search is local_tools.search_in_files; local_tools.search_docs is the same call. Do not pass include_dirs for .code-index." + Символы.ПС;
	КонецЕсли;
	Возврат "Author-only stage: write Vanessa Automation Gherkin under out/features/. Do not run 1C. "
		+ "Primary contract: in/vanessa-goal.md, then in/vanessa-brief.md if present, then expect.vanessa.scenario. "
		+ "Read in/docs/standard-steps.md before inventing steps. "
		+ "Missing prd.md or cfe-scope.md is OK — do not search for them. "
		+ "Do not call searxng. Prefer zero code-index; at most 2 calls only if a UI name is absent from agreements. "
		+ "First home.write = gate .feature by iteration 8; vanessa-report.md + manifest.json by iteration 12. "
		+ "Otherwise blocked — do not keep researching CF. "
		+ "Behavior is checked by the Vanessa run, not by searching the feature text. "
		+ "Write out/vanessa-report.md (verification table) and out/manifest.json (apply_mode=none)." + Символы.ПС;
КонецФункции

Функция ТекстПостРевью() Экспорт
	Возврат "Post-review fix mode: read in/architect-code-review.md. "
		+ "Apply Must fix and Поручение кодеру to existing out/src only. "
		+ "Do not cfe-init from scratch. Do not run Designer or ibcmd." + Символы.ПС;
КонецФункции

Функция ТекстСборщика(Вид)
	Если Вид = "cfe" Тогда
		Возврат "kind=cfe is not this role. Do not copy out/src to out/cfe. "
			+ "Write implement-report.md telling the orchestrator to build the binary from coder out/src via СборкаАртефакта.os, "
			+ "plus checklist.md and manifest.json (apply_mode=none). Then done=true." + Символы.ПС;
	КонецЕсли;
	Каталог = Вид;
	Элемент = ?(Вид = "epf", "ExternalDataProcessor", "ExternalReport");
	Файл = ?(Вид = "epf", "epf-scope.md", "erf-scope.md");
	Возврат "Package coder sources from in/coder/ into out/" + Каталог + "/ as a hierarchical configurator dump." + Символы.ПС
		+ "Read in/" + Файл + ", in/artifact.json, and in/code-index-contract.md. "
		+ "code-index repo=cf. Call only tools from Available MCP tools. Do not repeat find_symbol. "
		+ "Do not call code-index.search or get_file. "
		+ "Root file is <Name>.xml with element " + Элемент + ". "
		+ "Modules live under <Name>/Ext/ (ObjectModule.bsl and forms from the scope). "
		+ "Do not create out/cfe. Do not copy cfe-tests. Do not use extension directives. "
		+ "The orchestrator compiles this tree; do not run Designer or ibcmd." + Символы.ПС
		+ "Write implement-report.md (verification table), checklist.md, "
		+ "manifest.json (apply_mode=copy_out)." + Символы.ПС;
КонецФункции

Функция МассивПоля(Объект, Ключ)
	Значение = JsonУтилиты.ПолучитьПоле(Объект, Ключ);
	Если Значение = Неопределено Тогда
		Возврат Новый Массив;
	КонецЕсли;
	Если JsonУтилиты.ЭтоМассив(Значение) Тогда
		Возврат Значение;
	КонецЕсли;
	Результат = Новый Массив;
	Результат.Добавить(Значение);
	Возврат Результат;
КонецФункции
