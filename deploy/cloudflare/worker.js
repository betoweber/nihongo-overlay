// Gives the online copy an address with HTTPS, on Cloudflare's free plan and without a domain.
// A request goes from here through the tunnel to the server. Nothing is stored here.
export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    if (url.protocol === "http:") return Response.redirect("https://" + url.host + url.pathname + url.search, 308);
    const headers = new Headers(request.headers);
    // The server blocks an address after ten wrong passwords, so it needs the real one, not what the visitor claims.
    headers.set("X-Forwarded-For", request.headers.get("CF-Connecting-IP") || "unknown");
    headers.set("X-Forwarded-Proto", "https");
    try {
      return await env.YOMIBENTO.fetch("http://yomibento:8777" + url.pathname + url.search, {
        method: request.method, headers, body: request.body, redirect: "manual",
      });
    } catch {
      return Response.json({ error: "The server did not answer." }, { status: 502 });
    }
  },
};
