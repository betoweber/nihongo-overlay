# Where the reports arrive

The page 報告 of Yomibento sends a report here only when somebody presses "Send". This small program, a Cloudflare Pages Function, opens an issue for it in a **private** repository, signed in as a GitHub App. So nobody needs an account at GitHub, and the app's key is never in Yomibento itself, where anybody could take it out.

- `functions/report.js`: the program. It takes `POST /report` with the kind, the texts, a picture (JPEG), the version and the system, and nothing else.
- 10 reports a day from one address and 200 in all. For that it keeps a mark of the address for two days, from which the address cannot be told; the address itself is not kept.
- `node --test deploy/reports/report.test.mjs` tries it against a GitHub of its own.

## Setting it up

1. **A private repository** with a `main` branch, and a label for each of the five kinds in `report.js`.
2. **A GitHub App** of your own, without a webhook, that may write *Issues* and *Contents*, installed only on that repository. Keep its App ID, the number at the end of the installation's address, and a private key.
3. **Cloudflare**, in this folder, with your own ids in `wrangler.jsonc`:

   ```sh
   wrangler pages project create yomibento-reports --production-branch main
   wrangler kv namespace create COUNTS
   wrangler pages secret put APP_KEY < app.private-key.pem
   wrangler pages deploy
   ```

The address is `RECEIVER` in `yomibento/report.py`. `YOMIBENTO_REPORTS=https://…/report` sends the reports of one computer elsewhere.
