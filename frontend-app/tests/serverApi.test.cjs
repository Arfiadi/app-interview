const assert = require("node:assert/strict");
const fs = require("node:fs");
const Module = require("node:module");
const path = require("node:path");
const test = require("node:test");
const ts = require("typescript");

const sourcePath = path.resolve(__dirname, "../src/lib/serverApi.ts");
const source = fs.readFileSync(sourcePath, "utf8");
const compiled = ts.transpileModule(source, {
  compilerOptions: { module: ts.ModuleKind.CommonJS, target: ts.ScriptTarget.ES2020 },
}).outputText;
const serverApi = new Module(sourcePath, module);
serverApi.filename = sourcePath;
serverApi.paths = Module._nodeModulePaths(path.dirname(sourcePath));
serverApi._compile(compiled, sourcePath);

function mockResponse() {
  return {
    headers: {},
    setHeader(name, value) {
      this.headers[name] = value;
    },
    status(code) {
      this.statusCode = code;
      return this;
    },
    json(body) {
      this.body = body;
      return this;
    },
  };
}

function setNodeEnv(value, t) {
  const previous = process.env.NODE_ENV;
  process.env.NODE_ENV = value;
  t.after(() => {
    if (previous === undefined) delete process.env.NODE_ENV;
    else process.env.NODE_ENV = previous;
  });
}

test("session cookie is HttpOnly, SameSite, Secure in production, and encoded", (t) => {
  setNodeEnv("production", t);
  const response = mockResponse();

  serverApi.exports.setSessionCookie(response, "token value");

  assert.equal(
    response.headers["Set-Cookie"],
    "interview_session=token%20value; HttpOnly; SameSite=Lax; Path=/; Max-Age=86400; Secure",
  );
});

test("logout expires the HttpOnly session cookie", (t) => {
  setNodeEnv("production", t);
  const response = mockResponse();

  serverApi.exports.clearSessionCookie(response);

  assert.equal(
    response.headers["Set-Cookie"],
    "interview_session=; HttpOnly; SameSite=Lax; Path=/; Max-Age=0; Secure",
  );
});

test("backend auth headers are built from the server-side cookie", () => {
  const headers = serverApi.exports.authHeaders({ cookies: { interview_session: "secret-token" } }, true);

  assert.deepEqual(headers, {
    "Content-Type": "application/json",
    Authorization: "Bearer secret-token",
  });
});

test("unauthenticated BFF requests stop with 401", () => {
  const response = mockResponse();

  assert.equal(serverApi.exports.requireAuth({ cookies: {} }, response), null);
  assert.equal(response.statusCode, 401);
  assert.deepEqual(response.body, { message: "Silakan login kembali." });
});
