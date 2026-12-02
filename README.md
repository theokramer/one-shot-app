# one-shot-app: a Claude Code skill

**Pitch an app, answer a few clickable questions, sign in once, say "Go", and walk away.**
Hours later there's a complete, monetized iOS app (Expo or SwiftUI) in App Store Connect,
waiting only for your "submit".

## What one run does

1. **Pitch.** You describe the idea, optionally with a reference app or screenshot. It reads
   it back with the one viral feature it would build.
2. **Questions (clicks, not typing).** How big v1 should be (Focused MVP, **Complete v1**,
   or Flagship), which proposed features to add, the stack, money, backend, growth, store
   depth, name and price. "Quick setup" lets it pick sensible defaults for the rest.
   Want a mascot? It sketches three original concepts and you pick one.
3. **One permission card.** Tick what may run automatically (service setup, App Store
   Connect, GitHub + website, Chrome work) and a spend cap. That's the grant for the run.
4. **Sign in to everything at once.** It opens every login in Terminal and every site in
   Chrome for you and checks each one itself.
5. **One plan, one "Go".** Then no more questions.
6. **Unattended build.** Every feature on the checklist, tested by Claude in its own
   simulator, a completeness audit, onboarding + paywalls with A/B tests, store assets,
   App Store Connect filled, build uploaded and attached. You get a report and a short to-do list.

**Modules you can tick:**

| Area | Modules |
|---|---|
| Money | RevenueCat subscriptions · Superwall onboarding + multi-page paywall · free trial · win-back, promo offers, offer codes, cancel flow |
| Backend | Cloudflare Worker (AI keys server-side, D1/R2, website) · Supabase · GitHub repo + CI/CD · localization |
| Growth | Meta Ads, TikTok Ads and Apple Search Ads attribution (switchable after launch without a new build) · a TikTok/Reels clip |
| Store | screenshot variations · preview video · review walkthrough video · header/search art · custom product pages |
| Stack | Expo / React Native or native SwiftUI |

Every app gets a website with support, privacy, terms and imprint pages built from your saved details.

## Requirements

- macOS with Xcode, plus [Claude Code](https://claude.com/claude-code) (the desktop app is
  best: it adds the simulator panel and the browser)
- For App Store work, Apple Developer access and an App Store Connect key scoped to the task
- Free accounts and CLIs: GitHub (`gh`), RevenueCat (`rc`), Superwall (`superwall`), and
  optionally Cloudflare (`wrangler`), Supabase, a Gemini API key, and Meta/TikTok ad accounts
- **Plugins are your choice, none required**: on first run you pick your design research
  (Mobbin MCP, Appllama MCP, plain web research, or none), design skills
  (`appllama-app-design-skill`, `frontend-design`, or the built-in rules), image/video
  generation (Gemini API, Sunra, local Blender/Pillow, or none) and music (ACE-Step, silent,
  or your own track). Every step works with any combination.

The first run checks the tools and accounts needed for your choices. A local build does
not require App Store Connect or GitHub credentials.

## Install

```bash
git clone https://github.com/theokramer/one-shot-app.git ~/.claude/skills/one-shot-app
```

Then in Claude Code: `/one-shot-app`, or just say "build me an app".

## Your data stays yours

Keep personal data outside the skill folder. On first use it asks for what it needs
(mostly multiple choice) and saves it to
`~/.one-shot-app/` on your Mac:

| File | What |
|---|---|
| `config.json` | account keys (chmod 600). Secrets are typed only into a hidden terminal prompt, never into chat |
| `profile.json` | your library: identity, imprint, App Review contact, ad-account IDs, last menu answers, preferences, past apps |
| `learnings.md` | what it learned from your runs |

Nothing is asked twice. Each run needs fewer clicks than the last. Set `ONE_SHOT_HOME` to
keep the data somewhere else.

Local storage does not mean that data can never leave the machine. Imprint
details are published on app websites; review contact is sent to App Store Connect;
service integrations receive the account data they need. Anything printed by a tool or
included in chat enters the assistant context. The skill starts with a redacted summary
and uses local scripts for private fields. Enter personal contact details with
`profile.py set-private <field>` in your own terminal.

## Autonomy and safety

Everything that needs you happens before "Go": questions, the permission card, sign-ins.
After that the run works only inside what you ticked, for this app's own resources, and
puts anything else on your to-do list instead of stopping. Some things are never automated,
whatever you tick: typing passwords, 2FA codes, tokens or payment details; spending beyond
your cap; launching ads; accepting legal terms; deleting things the run didn't create; and
submitting for App Review, which happens only when you say so in chat. Details:
[permissions guide](references/permissions.md).

## Sharing a modified copy

```bash
python3 assets/scripts/package.py scan            # current files, including tracked private files
python3 assets/scripts/package.py scan --history  # also reachable commits and author metadata
python3 assets/scripts/package.py zip ~/Desktop   # filtered source package after a current-file scan
```

The scanner checks known personal values and common patterns; it cannot prove anonymity.
Review the output and any text or media manually. Git history and the repository owner's
GitHub identity remain public even when the latest files have been cleaned. Packaging
excludes private notes, environment files, contact exports and media, and does not include
Git history. It refuses to export into a nonempty directory so stale files cannot leak.

## License

Created and maintained by [Theo Kramer](https://github.com/theokramer). MIT, see [LICENSE](LICENSE).
