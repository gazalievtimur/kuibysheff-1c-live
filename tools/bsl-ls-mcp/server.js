import { Server } from "@modelcontextprotocol/sdk/server/index.js";
import { StdioServerTransport } from "@modelcontextprotocol/sdk/server/stdio.js";
import {
  CallToolRequestSchema,
  ListToolsRequestSchema,
} from "@modelcontextprotocol/sdk/types.js";
import { execFile, spawn } from "child_process";
import { mkdirSync, readFileSync, existsSync, rmSync } from "fs";
import { dirname, join, posix } from "path";
import { fileURLToPath, pathToFileURL } from "url";
import { tmpdir } from "os";
import { promisify } from "util";

const execFileAsync = promisify(execFile);
const here = dirname(fileURLToPath(import.meta.url));

const JAR_PATH =
  process.env.BSL_LS_JAR ||
  join(here, "..", "bsl-ls", "bsl-language-server.jar");

const JAVA_BIN = process.env.JAVA_HOME
  ? join(process.env.JAVA_HOME, "bin", process.platform === "win32" ? "java.exe" : "java")
  : "java";

const JAVA_XMX = process.env.BSL_LS_XMX || "1536m";
const WORKSPACE_DIR = (process.env.BSL_LS_WORKSPACE || "").trim();

// MCP hosts may start the bridge without LANG; then the JVM cannot decode
// Cyrillic paths (argv and file names) and bsl-language-server fails.
function javaEnv() {
  const env = { ...process.env };
  const locale = env.LC_ALL || env.LC_CTYPE || env.LANG || "";
  if (process.platform !== "win32" && !/utf-?8/i.test(locale)) {
    env.LC_ALL = "C.UTF-8";
  }
  return env;
}

const server = new Server(
  { name: "bsl-language-server", version: "1.1.0" },
  { capabilities: { tools: {} } }
);

function displayPath(filePath, srcDir) {
  let normalized = String(filePath || "").replace(/^file:\/\//, "");
  try {
    normalized = decodeURIComponent(normalized);
  } catch {
    // keep raw
  }
  if (/^\/[A-Za-z]:/.test(normalized)) {
    normalized = normalized.slice(1);
  }
  const src = posix.normalize(String(srcDir || "").replace(/\\/g, "/")).replace(/\/+$/, "");
  const rel = posix.normalize(normalized.replace(/\\/g, "/"));
  if (src && rel.toLowerCase().startsWith(src.toLowerCase() + "/")) {
    return rel.slice(src.length + 1);
  }
  return rel;
}

function textResult(text) {
  return { content: [{ type: "text", text: String(text) }] };
}

function fileUri(filePath) {
  return pathToFileURL(filePath).href;
}

function stripBom(text) {
  return String(text || "").replace(/^\uFEFF/, "");
}

function toLspPosition(args) {
  const line = Number(args?.line);
  const character = args?.character == null ? 1 : Number(args.character);
  if (!Number.isFinite(line) || line < 1) {
    throw new Error("line must be a 1-based integer");
  }
  if (!Number.isFinite(character) || character < 1) {
    throw new Error("character must be a 1-based integer");
  }
  return { line: line - 1, character: character - 1 };
}

class LspSession {
  constructor() {
    this.proc = null;
    this.nextId = 1;
    this.buffer = Buffer.alloc(0);
    this.pending = new Map();
    this.opened = new Map();
    this.startPromise = null;
    this.stderrTail = "";
  }

  alive() {
    return this.proc && this.proc.exitCode == null && !this.proc.killed;
  }

  async ensureStarted() {
    if (this.alive() && this.startPromise) {
      await this.startPromise;
      return;
    }
    this.startPromise = this.start().catch((err) => {
      this.startPromise = null;
      this.shutdownQuiet();
      throw err;
    });
    await this.startPromise;
  }

  async start() {
    this.shutdownQuiet();
    const javaArgs = [`-Xmx${JAVA_XMX}`, "-jar", JAR_PATH, "lsp"];
    this.proc = spawn(JAVA_BIN, javaArgs, {
      env: javaEnv(),
      stdio: ["pipe", "pipe", "pipe"],
    });
    this.buffer = Buffer.alloc(0);
    this.pending = new Map();
    this.opened = new Map();
    this.stderrTail = "";

    this.proc.stdout.on("data", (chunk) => this.onStdout(chunk));
    this.proc.stderr.on("data", (chunk) => {
      this.stderrTail = (this.stderrTail + chunk.toString("utf8")).slice(-4000);
    });
    this.proc.on("exit", (code, signal) => {
      const err = new Error(
        `BSL LS lsp exited code=${code} signal=${signal} ${this.stderrTail}`.trim()
      );
      for (const waiter of this.pending.values()) {
        waiter.reject(err);
      }
      this.pending.clear();
      this.startPromise = null;
    });

    const folders = WORKSPACE_DIR
      ? [{ uri: fileUri(WORKSPACE_DIR), name: "cf" }]
      : null;
    const init = await this.request(
      "initialize",
      {
        processId: process.pid,
        rootUri: folders ? folders[0].uri : null,
        capabilities: {
          workspace: { workspaceFolders: true, configuration: true },
          textDocument: {
            definition: { linkSupport: true },
            hover: { contentFormat: ["plaintext", "markdown"] },
            references: {},
            documentSymbol: { hierarchicalDocumentSymbolSupport: true },
          },
        },
        workspaceFolders: folders,
      },
      120000
    );
    if (init.error) {
      throw new Error(`LSP initialize failed: ${JSON.stringify(init.error)}`);
    }
    this.notify("initialized", {});
  }

  onStdout(chunk) {
    this.buffer = Buffer.concat([this.buffer, chunk]);
    while (true) {
      const headerEnd = this.buffer.indexOf("\r\n\r\n");
      if (headerEnd < 0) {
        return;
      }
      const header = this.buffer.slice(0, headerEnd).toString("ascii");
      const match = /Content-Length:\s*(\d+)/i.exec(header);
      if (!match) {
        this.buffer = this.buffer.slice(headerEnd + 4);
        continue;
      }
      const length = Number(match[1]);
      const bodyStart = headerEnd + 4;
      if (this.buffer.length < bodyStart + length) {
        return;
      }
      const body = this.buffer.slice(bodyStart, bodyStart + length).toString("utf8");
      this.buffer = this.buffer.slice(bodyStart + length);
      let msg;
      try {
        msg = JSON.parse(body);
      } catch {
        continue;
      }
      this.onMessage(msg);
    }
  }

  onMessage(msg) {
    if (msg.id != null && msg.method) {
      this.replyServerRequest(msg);
      return;
    }
    if (msg.id != null && this.pending.has(msg.id)) {
      const waiter = this.pending.get(msg.id);
      this.pending.delete(msg.id);
      waiter.resolve(msg);
    }
  }

  replyServerRequest(msg) {
    let result = null;
    if (msg.method === "workspace/configuration") {
      const items = msg.params?.items || [];
      result = items.map(() => ({}));
    } else if (msg.method === "window/workDoneProgress/create") {
      result = {};
    } else if (msg.method === "workspace/workspaceFolders") {
      result = WORKSPACE_DIR ? [{ uri: fileUri(WORKSPACE_DIR), name: "cf" }] : [];
    }
    this.send({ jsonrpc: "2.0", id: msg.id, result });
  }

  send(payload) {
    if (!this.proc || !this.proc.stdin.writable) {
      throw new Error("LSP process is not writable");
    }
    const body = Buffer.from(JSON.stringify(payload), "utf8");
    this.proc.stdin.write(`Content-Length: ${body.length}\r\n\r\n`);
    this.proc.stdin.write(body);
  }

  notify(method, params) {
    const payload = { jsonrpc: "2.0", method };
    if (params !== undefined) {
      payload.params = params;
    }
    this.send(payload);
  }

  request(method, params, timeoutMs = 60000) {
    const id = this.nextId++;
    const payload = { jsonrpc: "2.0", id, method };
    if (params !== undefined) {
      payload.params = params;
    }
    return new Promise((resolve, reject) => {
      const timer = setTimeout(() => {
        this.pending.delete(id);
        reject(new Error(`LSP timeout ${method}`));
      }, timeoutMs);
      this.pending.set(id, {
        resolve: (msg) => {
          clearTimeout(timer);
          resolve(msg);
        },
        reject: (err) => {
          clearTimeout(timer);
          reject(err);
        },
      });
      try {
        this.send(payload);
      } catch (err) {
        clearTimeout(timer);
        this.pending.delete(id);
        reject(err);
      }
    });
  }

  async openDocument(filePath) {
    if (!existsSync(filePath)) {
      throw new Error(`file not found: ${filePath}`);
    }
    const uri = fileUri(filePath);
    const text = stripBom(readFileSync(filePath, "utf8"));
    const prev = this.opened.get(uri);
    if (!prev) {
      this.notify("textDocument/didOpen", {
        textDocument: { uri, languageId: "bsl", version: 1, text },
      });
      this.opened.set(uri, { version: 1, text });
    } else if (prev.text !== text) {
      const version = prev.version + 1;
      this.notify("textDocument/didChange", {
        textDocument: { uri, version },
        contentChanges: [{ text }],
      });
      this.opened.set(uri, { version, text });
    }
    return uri;
  }

  shutdownQuiet() {
    if (!this.proc) {
      return;
    }
    const proc = this.proc;
    this.proc = null;
    try {
      if (proc.stdin.writable) {
        const shutdown = Buffer.from(
          JSON.stringify({ jsonrpc: "2.0", id: this.nextId++, method: "shutdown" }),
          "utf8"
        );
        proc.stdin.write(`Content-Length: ${shutdown.length}\r\n\r\n`);
        proc.stdin.write(shutdown);
        const exitMsg = Buffer.from(JSON.stringify({ jsonrpc: "2.0", method: "exit" }), "utf8");
        proc.stdin.write(`Content-Length: ${exitMsg.length}\r\n\r\n`);
        proc.stdin.write(exitMsg);
      }
    } catch {
      // process may already be gone
    }
    try {
      proc.kill();
    } catch {
      // ignore
    }
  }
}

const lsp = new LspSession();

function stopLsp() {
  lsp.shutdownQuiet();
}

process.on("exit", stopLsp);
process.on("SIGINT", () => {
  stopLsp();
  process.exit(0);
});
process.on("SIGTERM", () => {
  stopLsp();
  process.exit(0);
});
process.stdin.on("close", stopLsp);

const positionProps = {
  path: {
    type: "string",
    description: "Абсолютный путь к файлу .bsl / .os",
  },
  line: {
    type: "integer",
    description: "Строка, нумерация с 1",
  },
  character: {
    type: "integer",
    description: "Колонка, нумерация с 1. Если не указана, берётся 1",
  },
};

server.setRequestHandler(ListToolsRequestSchema, async () => ({
  tools: [
    {
      name: "analyze",
      description:
        "Статический анализ BSL (1С) через BSL Language Server. Возвращает диагностики по файлам.",
      inputSchema: {
        type: "object",
        properties: {
          srcDir: {
            type: "string",
            description: "Абсолютный путь к каталогу с исходниками (.bsl / .os)",
          },
          configFile: {
            type: "string",
            description: "Опциональный путь к .bsl-language-server.json",
          },
        },
        required: ["srcDir"],
      },
    },
    {
      name: "version",
      description: "Версия BSL Language Server",
      inputSchema: { type: "object", properties: {} },
    },
    {
      name: "document_symbols",
      description:
        "Дерево процедур и функций модуля. path — абсолютный путь к .bsl. Вызывать после того, как файл уже найден.",
      inputSchema: {
        type: "object",
        properties: {
          path: positionProps.path,
        },
        required: ["path"],
      },
    },
    {
      name: "hover",
      description:
        "Hover по символу в позиции: сигнатура, тип, документация. line и character с 1.",
      inputSchema: {
        type: "object",
        properties: positionProps,
        required: ["path", "line"],
      },
    },
    {
      name: "definition",
      description:
        "Определение символа в позиции. line и character с 1. Для перехода в другой модуль нужен уже найденный файл.",
      inputSchema: {
        type: "object",
        properties: positionProps,
        required: ["path", "line"],
      },
    },
    {
      name: "find_references",
      description: "Ссылки на символ в позиции. line и character с 1.",
      inputSchema: {
        type: "object",
        properties: positionProps,
        required: ["path", "line"],
      },
    },
  ],
}));

async function callLsp(method, args, extraParams) {
  await lsp.ensureStarted();
  const filePath = String(args?.path || "");
  if (!filePath) {
    throw new Error("path is required");
  }
  const uri = await lsp.openDocument(filePath);
  const params = { textDocument: { uri }, ...(extraParams || {}) };
  if (method !== "textDocument/documentSymbol") {
    params.position = toLspPosition(args);
  }
  const response = await lsp.request(method, params, 60000);
  if (response.error) {
    throw new Error(JSON.stringify(response.error));
  }
  return response.result;
}

server.setRequestHandler(CallToolRequestSchema, async (request) => {
  const { name, arguments: args } = request.params;

  if (name === "version") {
    try {
      const { stdout } = await execFileAsync(JAVA_BIN, ["-jar", JAR_PATH, "--version"], {
        env: javaEnv(),
      });
      return textResult(stdout.trim());
    } catch (e) {
      return textResult(`Ошибка: ${e.message}`);
    }
  }

  if (name === "analyze") {
    const { srcDir } = args || {};
    const configFile = (args || {}).configFile || process.env.BSL_LS_CONFIG;
    const outputDir = join(tmpdir(), `bsl-ls-${Date.now()}`);
    mkdirSync(outputDir, { recursive: true });

    const javaArgs = [
      "-jar",
      JAR_PATH,
      "analyze",
      "--srcDir",
      srcDir,
      "--reporter",
      "json",
      "--outputDir",
      outputDir,
    ];
    if (configFile) {
      javaArgs.push("--configuration", configFile);
    }

    try {
      await execFileAsync(JAVA_BIN, javaArgs, { timeout: 120_000, env: javaEnv() });

      const reportFile = join(outputDir, "bsl-json.json");
      if (!existsSync(reportFile)) {
        rmSync(outputDir, { recursive: true, force: true });
        return textResult("Анализ завершён. Диагностик не найдено.");
      }

      const report = JSON.parse(readFileSync(reportFile, "utf-8"));
      const fileinfos = report.fileinfos || report;
      const issues = [];
      let totalErrors = 0;
      let totalWarnings = 0;

      for (const fileEntry of fileinfos) {
        const fileDiags = fileEntry.diagnostics || [];
        if (fileDiags.length === 0) {
          continue;
        }
        totalErrors += fileDiags.filter((d) => d.severity === "Error").length;
        totalWarnings += fileDiags.filter((d) => d.severity === "Warning").length;
        const relPath = displayPath(fileEntry.path || fileEntry.fileUri || "", srcDir);
        for (const d of fileDiags) {
          const line = d.range?.start?.line ?? 0;
          const sevMap = {
            Error: "ОШИБКА",
            Warning: "ПРЕДУПРЕЖДЕНИЕ",
            Information: "ИНФО",
            Hint: "ПОДСКАЗКА",
          };
          const sev = sevMap[d.severity] || d.severity;
          issues.push(`${sev} ${relPath}:${line + 1} — ${d.message} [${d.code}]`);
        }
      }

      rmSync(outputDir, { recursive: true, force: true });
      const summary = `Итого: ${totalErrors} ошибок, ${totalWarnings} предупреждений\n\n`;
      return textResult(summary + (issues.length > 0 ? issues.join("\n") : "Диагностик нет."));
    } catch (e) {
      rmSync(outputDir, { recursive: true, force: true });
      return textResult(`Ошибка анализа: ${e.message}`);
    }
  }

  try {
    if (name === "document_symbols") {
      const result = await callLsp("textDocument/documentSymbol", args);
      return textResult(JSON.stringify(result ?? [], null, 2));
    }
    if (name === "hover") {
      const result = await callLsp("textDocument/hover", args);
      return textResult(result == null ? "null" : JSON.stringify(result, null, 2));
    }
    if (name === "definition") {
      const result = await callLsp("textDocument/definition", args);
      return textResult(JSON.stringify(result ?? [], null, 2));
    }
    if (name === "find_references") {
      const result = await callLsp("textDocument/references", args, {
        context: { includeDeclaration: true },
      });
      return textResult(JSON.stringify(result ?? [], null, 2));
    }
  } catch (e) {
    return textResult(`Ошибка LSP: ${e.message}`);
  }

  return textResult(`Неизвестный инструмент: ${name}`);
});

const transport = new StdioServerTransport();
await server.connect(transport);
