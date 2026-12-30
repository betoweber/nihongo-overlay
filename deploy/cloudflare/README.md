# An address with HTTPS from Cloudflare

For an online copy on your own server when you have no domain. You get a fixed address like `yomibento.YOUR-NAME.workers.dev` and open no
port. It fits the free plan, with 100,000 requests a day. [Workers VPC](https://developers.cloudflare.com/workers-vpc/), which joins the
two sides, is in beta: free for now, and it may change.

```
phone or computer ── HTTPS ──> Worker (worker.js) ──> tunnel ──> Study on your server
```

Anyone who has the address sees the sign-in page, so choose a long password. Ten wrong ones block the visitor for five minutes. Cloudflare
carries the traffic and could read it; the data stays on your server.

1. Create a free account at [dash.cloudflare.com](https://dash.cloudflare.com/sign-up/workers-and-pages).
2. In **Workers VPC**, **Tunnels**, create a tunnel. The command it shows contains a long token. Put the token in `deploy/.env`, which already
   has your password, and start both parts:

   ```sh
   echo "CLOUDFLARE_TUNNEL_TOKEN=the-token" >> deploy/.env && chmod 600 deploy/.env
   docker compose -f deploy/compose.yml --profile cloudflare up -d --build
   ```

   The tunnel needs outgoing UDP on port 7844.
3. In **VPC Services**, create a service: your tunnel, host `yomibento`, HTTP port `8777`, and the tunnel as resolver. Copy its id into
   `wrangler.jsonc`, in place of `YOUR_SERVICE_ID`.
4. Publish the Worker from any computer with Node.js. It prints the address:

   ```sh
   cd deploy/cloudflare && npx wrangler login && npx wrangler deploy
   ```

5. Enter that address and the password in Study's settings, and open it on the phone.
