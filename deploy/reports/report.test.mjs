// node --test deploy/reports/report.test.mjs. The receiver against a GitHub of our own that only writes down what it is asked.
import assert from "node:assert/strict";
import { createVerify, generateKeyPairSync } from "node:crypto";
import { createServer } from "node:http";
import { after, before, beforeEach, test } from "node:test";
import { onRequestPost } from "./functions/report.js";

const { publicKey, privateKey } = generateKeyPairSync("rsa", { modulusLength: 2048,
  privateKeyEncoding: { type: "pkcs1", format: "pem" }, publicKeyEncoding: { type: "spki", format: "pem" } }); // as GitHub gives an app's key
let asked = [], env, broken = false;
const github = createServer((request, response) => {
  let body = "";
  request.on("data", part => { body += part; });
  request.on("end", () => {
    asked.push({ method: request.method, path: request.url, token: request.headers.authorization.split(" ")[1], body: JSON.parse(body) });
    response.writeHead(broken && request.url.endsWith("/issues") ? 500 : 201, { "Content-Type": "application/json" });
    response.end(JSON.stringify({ token: "for-an-hour" }));
  });
});
before(() => new Promise(done => github.listen(0, "127.0.0.1", done)));
after(() => github.close());
beforeEach(() => {
  const kept = new Map();
  asked = [];
  broken = false;
  env = { GITHUB: `http://127.0.0.1:${github.address().port}`, REPOSITORY: "somebody/reports", APP_ID: "12", INSTALLATION_ID: "34", APP_KEY: privateKey,
    COUNTS: { get: async k => kept.get(k) ?? null, put: async (k, v) => { kept.set(k, v); }, kept } };
});

async function send(told, { address = "192.0.2.1", headers = {} } = {}) {
  const body = typeof told === "string" ? told : JSON.stringify(told);
  const request = new Request("https://example.org/report", { method: "POST", body,
    headers: { "X-Yomibento": "1", "Content-Length": String(Buffer.byteLength(body)), "CF-Connecting-IP": address, ...headers } });
  return (await onRequestPost({ request, env })).status;
}
const told = { kind: "Wrong word", japanese: "猫だ。\nうん。", translation: "A cat.", more: "It says ```dog``` @somebody", picture: "/9j/AAAA", version: "0.2.1", system: "Linux" };

test("a report becomes an issue with its picture", async () => {
  assert.equal(await send(told), 201);
  const [token, picture, issue] = asked;
  const [head, claims, mark] = token.token.split(".");
  assert.ok(createVerify("RSA-SHA256").update(`${head}.${claims}`).verify(publicKey, mark, "base64url"));
  assert.equal(JSON.parse(Buffer.from(claims, "base64url")).iss, "12");
  assert.equal(token.path, "/app/installations/34/access_tokens");
  assert.deepEqual(token.body, { repositories: ["reports"], permissions: { issues: "write", contents: "write" } });
  assert.match(picture.path, /^\/repos\/somebody\/reports\/contents\/pictures\/[\w-]+\.jpg$/);
  assert.equal(picture.body.content, told.picture);
  assert.equal(issue.path, "/repos/somebody/reports/issues");
  assert.equal(issue.token, "for-an-hour");
  assert.equal(issue.body.title, "Wrong word: 猫だ。 うん。");
  assert.deepEqual(issue.body.labels, ["Wrong word"]);
  assert.ok(issue.body.body.includes("````text\n" + told.more + "\n````")); // nobody is told, nothing ends the block
  assert.ok(issue.body.body.includes("0.2.1, Linux") && issue.body.body.includes("/blob/main/pictures/"));
});

test("only what the page sends is taken", async () => {
  assert.equal(await send(told, { headers: { "X-Yomibento": "" } }), 403);
  assert.equal(await send(told, { headers: { "Content-Length": "9000000" } }), 413);
  assert.equal(await send("no"), 400);
  assert.equal(await send("null"), 400);
  assert.equal(await send({ ...told, kind: "Buy this" }), 400);
  assert.equal(await send({ ...told, picture: "PHN2Zz4=" }), 400);
  assert.equal(await send({ kind: told.kind, translation: "A cat." }), 400);
  assert.equal(asked.length, 0);
});

test("a day has an end for one address and for all, and no address is written down", async () => {
  for (let i = 0; i < 10; i++) assert.equal(await send(told), 201);
  assert.equal(await send(told), 429);
  assert.equal(await send(told, { address: "192.0.2.2" }), 201);
  assert.ok(![...env.COUNTS.kept.keys()].some(k => k.includes("192.0.2")));
  env.COUNTS.kept.set(`${new Date().toISOString().slice(0, 10)} all`, "200");
  assert.equal(await send(told, { address: "192.0.2.3" }), 429);
});

test("GitHub not answering is told", async () => {
  broken = true;
  assert.equal(await send(told), 502);
});
