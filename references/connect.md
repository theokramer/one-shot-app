# Phase 4: sign in to everything, prove it, provision

The hard gate between the questions and the plan. When it passes, nothing the unattended
run needs can be missing. Do it in this order and keep the user's part to **one message
with one numbered checklist**, so they sit through it once:

1. Machine check (4.1), run by you.
2. **The sign-in message** (4.0): every install, Terminal login, `/mcp` auth and Chrome
   sign-in the chosen modules need, in one list.
3. Verify each item yourself (4.4) while they work through it; report "✓ / still missing"
   in one short line per item and re-check until all pass.
4. Provision the accounts the run will write to (4.2) under the permission card's grant.
5. The attended block (4.3): only the steps that need the user's hands (Apple 2FA via
   `rc setup apple`, token pastes, ad-account setup).

A missing item that belongs to a module the user doesn't want after all: offer to drop
the module (one card), and record that in `docs/RUN.md`. Never start the unattended run
with a failing check for something the plan uses.

## 4.0 The sign-in message

Build it from preflight's output and the chosen modules. Start each Terminal login for the
user in the Terminal panel with `mcp__terminal__run_in_terminal` (one tab per login, so the
user only clicks Allow in the browser or types the code), and say which tab is which.
Load the Chrome tools in one `ToolSearch` call and open each site in a **new tab** of the
user's Chrome so they only sign in. Example:

> Before I start, please sign in to these (I've opened each one for you):
>
> **Terminal** (tabs are open, just follow the prompt):
> 1. `gh auth login` — GitHub
> 2. `rc auth login` — RevenueCat
> 3. `superwall login` — Superwall
> 4. `npx wrangler login` — Cloudflare
>
> **Chrome** (tabs are open):
> 5. appstoreconnect.apple.com — App Store Connect
> 6. developers.facebook.com + business.facebook.com — Meta (only with Meta attribution)
>
> **Claude** (type `/mcp` and authorize): 7. Mobbin · 8. Appllama
>
> **Your secrets, in your terminal only**: 9. `python3 ~/.claude/skills/one-shot-app/assets/scripts/setup.py secret gemini.apiKey`
>
> Say "done" when you're through. I check each one myself.

If the Claude in Chrome extension isn't connected, say so in this message (the user
connects it once) instead of silently switching to the built-in browser, which doesn't
share Chrome's sign-ins.

---

## 4.1 Machine check (automatic, ~30 s)

```bash
python3 "$SKILL/assets/scripts/preflight.py" \
  --modules core,asc,revenuecat,superwall,cloudflare,meta,tiktok,gemini   # only the ticked ones
```

It checks each tool, each login and each key for the given modules, and prints **one
consolidated list** of what's missing with the exact command. Show that list to the user
as a single block, for example:

> To run fully on its own, the run needs these once:
>
> ```bash
> brew install revenuecat/tap/rc
> ```
> ```bash
> rc auth login
> ```
> ```bash
> npx wrangler login
> ```
>
> Run them in your terminal (or tell me to run the installs; logins have to be yours),
> then say "done".

- **Installs** (`brew install …`, `npm i -g …`, `pip install …`): run them yourself once the
  user OKs. They're local and reversible.
- **Logins** (`gh auth login`, `superwall login`, `rc auth login`, `npx wrangler login`,
  `supabase login`): the user runs these. They open a browser or ask for a code.
- **MCP servers that need auth** (Mobbin, Supabase, Appllama): tell the user to authorize
  them via `/mcp`. Claude can't start OAuth itself. Only the tools picked in card T are needed. If
  one can't be connected, offer to drop it (the run falls back to the other chosen sources,
  or to web research) and record that in `docs/RUN.md`.
- **Gemini key**: if `gemini.apiKey` is in config and preflight gets HTTP 429 ("spending
  cap"), the user has to raise the cap in Google Cloud. A Gemini *subscription* (AI Pro,
  Edu) does **not** fund the API. Say this up front if any spend is planned.

Re-run the affected checks until they pass. With the "App Store Connect" grant and
Superwall chosen, run `preflight.py … --fix` once after `superwall login`: it loads the team
key into Superwall's signed ASC proxy so `superwall asc …` works. `asc.py` (the direct
API) is the fallback for anything the proxy can't do.

Preflight also reads the library (`~/.one-shot-app/profile.json`). Missing imprint or review-contact data
shows up under "Needs you". It should already have been collected in intake step 3; if
not, ask for it now in the same message as the logins.

**Use the library to shorten the attended block.** If `accounts.metaAdAccountId` /
`tiktokAdvertiserId` are saved, link to those accounts directly instead of searching for
them, and skip "create an ads account". Every ID discovered during this block (new ad
account, business portfolio, support inbox) is saved with `profile.py set accounts.…`
before you move on.

## 4.2 Provision the accounts that the attended steps need

Covered by the permission card's "Set up services" grant (otherwise these commands go on
the to-do list, fully written out). Record every ID in `docs/RUN.md` as you go.

1. Check the store name is free (US + DE iTunes search) and the bundle ID is unused.
2. `rc projects create --name <App>` → `rc apps create` (App Store, bundle ID). Save the
   IDs to `docs/RUN.md`. Don't touch the default project.
3. `superwall apps create` (or `superwall bootstrap`), and save the IDs.
4. Cloudflare: `npx wrangler deploy` of an empty Worker `<kebab>-api` and the site Worker
   `<kebab>`, so the URLs exist for the privacy policy and the SDK config.

## 4.3 The attended block (user at the keyboard, ~5–10 min)

Present it as **one numbered checklist**, run it, and confirm each item with a check of
your own (never take "done" on faith):

| # | Step | Who | How Claude verifies |
|---|---|---|---|
| 1 | `rc setup apple <rc-app> --project-id <p>`: sign in, 2FA, **create the app** with the exact store name, create both keys | user in terminal (`mcp__terminal__run_in_terminal` to start it, so the user just types) | poll `superwall asc get "/v1/apps?filter[bundleId]=…"` until total ≥ 1; `rc apps show` shows the keys configured |
| 2 | Chrome: sign in to **appstoreconnect.apple.com** (only if an unattended-Chrome ASC item is planned) | user | open ASC in a new tab and see the Apps page, not the login |
| 3 | Chrome: sign in to **developers.facebook.com** + Business Manager (Meta ticked) | user | Claude opens My Apps |
| 4 | Claude creates the Meta app, adds iOS + bundle ID, links the ad account (tick "Create & connect") | Claude in Chrome | App ID recorded in `docs/RUN.md` |
| 5 | **User pastes** the Meta client token into RevenueCat → app → Integrations → Meta Ads (App Events API) and into `wrangler secret put META_CLIENT_TOKEN` if the server needs it | user | `rc` shows the integration; the Worker config endpoint responds |
| 6 | Chrome: sign in to **ads.tiktok.com** (TikTok ticked). If there's no ads account, the **user** completes company/industry/payment | user | Claude sees Events Manager |
| 7 | OpenAI key (if wanted): user runs `npx wrangler secret put OPENAI_API_KEY` | user | `wrangler secret list` shows the name |
| 7b | Apple server notifications → RevenueCat: **user** checks the existing Production and Sandbox routes in ASC → App Information. For a new direct connection, apply RevenueCat's setup to both or paste the URL privately into both and choose V2. Before changing an existing route, confirm the affected consumer and agree how to preserve delivery, including forwarding if needed. | user | Verify the approved app and both configured environments with the user or a test notification, without exposing the URLs in tool output or logs. |
| 8 | Paid Apps Agreement is active (ASC → Business) | user, only if it isn't | asc.py / Chrome check |
| 9 | Simulator panel attach, to accept device access once | Claude | screenshot works |

Rules for this block:

- The user signs in themselves; Claude never types a password or code. Load all the
  Chrome tools in one `ToolSearch` call. Work in new tabs. If the extension isn't
  connected, ask the user to connect it, and don't fall back silently.
- The built-in browser pane **doesn't share** the user's Chrome sign-ins. Use Claude in
  Chrome for anything the user signed into in Chrome.
- Never type a password, 2FA code, API token, client token or payment detail, even if
  the user offers or insists. Hand over the exact field and the exact value's location
  ("App settings → Advanced → Client token").
- The user accepts developer terms. Creating the Meta app and linking an ad account are
  covered by the "Chrome work" grant; without it they go on the to-do list.

## 4.4 Prove the unattended path

Run one real read per chosen surface while the user works through 4.0, and record each
result in `docs/RUN.md`:

- `superwall asc get /v1/apps/<id>` → 200
- `rc offerings list --project-id <p>` → 200
- `npx wrangler whoami` → logged in
- Chrome tab on ASC shows the app (if planned)
- `gh api user` → 200
- Gemini `GET /v1beta/models` → 200 (if spend is allowed)
- Each `/mcp` research tool answers one cheap call (Mobbin search, Appllama `get_credits`)
- Simulator panel `attach` works (accepts device access once, while the user is here)

Only now go to step 5 of [intake.md](intake.md) (the plan).

---

## What can never be pre-authorized (put it on the to-do list)

- Submitting for App Review
- Paid Apps Agreement, banking, tax
- Typing a password, 2FA code, token or payment detail anywhere
- Launching or funding ads
- Anything costing money beyond the cap
- Registering the TikTok app in Events Manager, and saving the Meta iPhone Store ID (both
  need the app to be live)
