// Takes a report from Ukiwa's page 報告 and opens an issue for it, as a GitHub App, in a private repository.
// The app's key stays here: in Ukiwa itself anybody could take it out.
const KINDS = ["Wrong translation", "Wrong word", "Wrong sound", "Text not read", "Something else"];
const FIELDS = { japanese: 4000, translation: 4000, more: 4000, version: 40, system: 80 };
const BYTES = 3_000_000; // the whole request
const EACH = 10, ALL = 200; // reports a day: of one address, of everybody

const answer = (status, error) => Response.json(error ? { error } : { ok: true }, { status });
const encoded = bytes => btoa(String.fromCharCode(...new Uint8Array(bytes)));
const forUrl = text => text.replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");

// Not exact when two arrive at once, and need not be.
async function tooMany(env, address) {
  const day = new Date().toISOString().slice(0, 10);
  // Not the address itself: a mark of it that cannot be turned back, for one day.
  const mark = encoded(await crypto.subtle.digest("SHA-256", new TextEncoder().encode(`${day} ${address} ${env.APP_KEY}`))).slice(0, 22);
  const counts = await Promise.all([[`${day} ${mark}`, EACH], [`${day} all`, ALL]].map(async ([key, most]) => [key, most, Number(await env.COUNTS.get(key)) || 0]));
  if (counts.some(([, most, n]) => n >= most)) return true;
  await Promise.all(counts.map(([key, , n]) => env.COUNTS.put(key, String(n + 1), { expirationTtl: 172800 })));
  return false;
}

// GitHub gives the key as PKCS#1 and the browser's cryptography takes PKCS#8, which is the same with a few bytes before it.
function key(pem) {
  const bytes = Uint8Array.from(atob(pem.replace(/-----[^-]+-----/g, "").replace(/\s/g, "")), c => c.charCodeAt(0));
  if (!pem.includes("RSA PRIVATE KEY")) return bytes;
  const long = n => [0x82, n >> 8, n & 255];
  const start = [2, 1, 0, 0x30, 13, 6, 9, 0x2a, 0x86, 0x48, 0x86, 0xf7, 13, 1, 1, 1, 5, 0, 4, ...long(bytes.length)];
  return Uint8Array.from([0x30, ...long(start.length + bytes.length), ...start, ...bytes]);
}

async function github(env, token, method, path, body) {
  const response = await fetch((env.GITHUB || "https://api.github.com") + path, { method, body: JSON.stringify(body),
    headers: { Authorization: "Bearer " + token, Accept: "application/vnd.github+json", "Content-Type": "application/json", "User-Agent": "yomibento-reports" } });
  if (!response.ok) throw new Error(`${method} ${path.split("/").slice(0, 5).join("/")}: ${response.status}`);
  return response.json();
}

let held = { token: "", until: 0 };
async function signIn(env) {
  const now = Math.floor(Date.now() / 1000);
  if (held.until > now) return held.token;
  const part = value => forUrl(btoa(JSON.stringify(value)));
  const claim = `${part({ alg: "RS256", typ: "JWT" })}.${part({ iat: now - 60, exp: now + 300, iss: env.APP_ID })}`;
  const signer = await crypto.subtle.importKey("pkcs8", key(env.APP_KEY), { name: "RSASSA-PKCS1-v1_5", hash: "SHA-256" }, false, ["sign"]);
  const signed = forUrl(encoded(await crypto.subtle.sign("RSASSA-PKCS1-v1_5", signer, new TextEncoder().encode(claim))));
  const { token } = await github(env, `${claim}.${signed}`, "POST", `/app/installations/${env.INSTALLATION_ID}/access_tokens`,
    { repositories: [env.REPOSITORY.split("/")[1]], permissions: { issues: "write", contents: "write" } });
  held = { token, until: now + 3000 };
  return token;
}

// As it was written: nothing in it becomes a link, a name that is told, or a picture from elsewhere.
function quoted(text) {
  const fence = "`".repeat(Math.max(3, ...[...text.matchAll(/`+/g)].map(run => run[0].length + 1)));
  return `${fence}text\n${text}\n${fence}`;
}

export async function onRequestPost({ request, env }) {
  if (request.headers.get("X-Ukiwa") !== "1" && request.headers.get("X-Yomibento") !== "1") return answer(403, "Not allowed.");
  if (!(Number(request.headers.get("Content-Length")) <= BYTES)) return answer(413, "Too large.");
  let told;
  try { told = await request.json(); } catch { return answer(400, "Not a report."); }
  if (!told || !KINDS.includes(told.kind)) return answer(400, "Not a report.");
  const given = {};
  for (const [name, most] of Object.entries(FIELDS)) given[name] = String(told[name] ?? "").replace(/\r/g, "").trim().slice(0, most);
  const picture = told.picture || "";
  // The first letters of a JPEG in base64.
  if (picture && (typeof picture !== "string" || !picture.startsWith("/9j/") || !/^[A-Za-z0-9+/]+=*$/.test(picture))) return answer(400, "Not a picture.");
  if (!given.japanese && !given.more && !picture) return answer(400, "The report is empty.");
  if (await tooMany(env, request.headers.get("CF-Connecting-IP") || "")) return answer(429, "Too many reports today.");
  try {
    const token = await signIn(env), repository = "/repos/" + env.REPOSITORY;
    let shown = "";
    if (picture) {
      const name = `pictures/${new Date().toISOString().slice(0, 10)}-${crypto.randomUUID()}.jpg`;
      await github(env, token, "PUT", `${repository}/contents/${name}`, { message: "Picture of a report", content: picture });
      shown = `![The game's window](https://github.com/${env.REPOSITORY}/blob/main/${name}?raw=true)`;
    }
    const body = [["Japanese text", given.japanese], ["The translation it gave", given.translation], ["What happened", given.more],
      ["Ukiwa", [given.version, given.system].filter(Boolean).join(", ")]]
      .filter(([, text]) => text).map(([title, text]) => `### ${title}\n\n${quoted(text)}`).concat(shown || []).join("\n\n");
    const first = given.japanese.split("\n").join(" ").slice(0, 60);
    await github(env, token, "POST", `${repository}/issues`, { title: first ? `${told.kind}: ${first}` : told.kind, body, labels: [told.kind] });
    return answer(201);
  } catch (e) {
    held = { token: "", until: 0 };
    console.error(e.message);
    return answer(502, "The report could not be passed on.");
  }
}
