---
name: one-shot-app
description: Build a complete, monetized, shippable iOS app (Expo or SwiftUI) from one pitch in one run. A short attended block up front (pitch, how big the app should be, features, store depth, one permission card, every sign-in in Terminal and Chrome, one plan to approve with "Go"), then hours of unattended work until the app is in App Store Connect, waiting only for the user's "submit". Use when the user wants a new app, says "build me an app", "one-shot", invokes /one-shot-app, or wants to repeat the one-shot setup for a new idea.
user-invocable: true
---

# One-Shot App

Pitch → questions → **sign in to everything** → one plan → "Go" → **walk away** → a
complete, polished app in App Store Connect, waiting only for the user's "submit".

Before you start, read [references/learnings.md](references/learnings.md) (gotchas, real
App Review rejections). Read only the task-relevant parts of the user's private
`~/.one-shot-app/learnings.md`, and never print it or `profile.json` in full.

## The contract with the user

The user is present for **one attended block at the start** (~10–20 min, mostly clicking).
After "Go" they can walk away. The Mac stays on, plugged in and awake.

```
 ATTENDED (~10–20 min)                            UNATTENDED (hours)
 ┌────────────────────────────────────────────┐
 │ 0 Library      load what's known (silent)  │   ┌─────────────────────────────────────────┐
 │ 1 Pitch        "What app do you want?"     │   │ 6 Research, scaffold, build every       │
 │ 2 Questions    size of the app, features,  │   │   feature in FEATURES.md + QA loop      │
 │                money, backend, growth,     │   │ 7 Monetization, onboarding, paywalls    │
 │                store depth, name, price    │──▶│ 8 Backend, ads SDKs, localization       │
 │ 3 Permissions  one card: what may run      │   │ 9 Store assets, ASC fill, website       │
 │                automatically + spend cap   │   │10 Completeness audit, upload, attach    │
 │ 4 Sign-ins     Terminal + Chrome + /mcp,   │   │11 Final report + the user's short to-do │
 │                each one verified by Claude │   └─────────────────────────────────────────┘
 │ 5 Plan         one approval: "Go"          │
 └────────────────────────────────────────────┘
```

**After "Go", never ask a question.** A decision that comes up is yours: decide it and write
it into `docs/DECISIONS.md`. Something that truly needs the user (a password, 2FA, a token
paste, a payment detail, a click only a human may make, an action outside the granted
scope) never stops the run: do everything else and put it on the final to-do list. A run
that stalls at hour two waiting for an answer has failed. That's why phases 3 and 4 exist.

## Phase map

| # | Phase | Mode | Reference |
|---|---|---|---|
| 0 | First-run setup if needed (`setup.py status`), else load the library silently | ⏸ first run only | [intake.md §0](references/intake.md#0-first-run-setup-and-the-library) |
| 1 | Pitch, then read back what you understood + the one viral feature | ⏸ | [intake.md §1](references/intake.md#1-pitch) |
| 2 | Question cards: **app size** + features, stack, money, backend, growth, store depth, experiments, name, pricing, mascot | ⏸ | [intake.md §2–3](references/intake.md#2-the-question-cards) · [scope.md](references/scope.md) · [modules.md](references/modules.md) · [mascot.md](references/mascot.md) |
| 3 | **Permissions**: one card, the standing grant for this run, plus the spend cap | ⏸ | [permissions.md](references/permissions.md) |
| 4 | **Sign-ins**: install, log in (Terminal + Chrome + `/mcp`), prove every credential, provision accounts, keep-awake | ⏸ **hard gate** | [connect.md](references/connect.md) |
| 5 | Plan: `docs/SPEC.md`, `docs/FEATURES.md`, `docs/DESIGN.md`, `docs/PLAN.md`, `docs/RUN.md`, a ≤15-line summary, **"Go?"** | ⏸ **last question** | [intake.md §5](references/intake.md#5-the-plan-the-last-question) |
| 6 | Research matrix, scaffold, build **every feature in FEATURES.md** (first win + retention loop first), autonomous QA loop | ▶ | [scope.md](references/scope.md) · [research-sources.md](references/research-sources.md) · [mobbin-playbook.md](references/mobbin-playbook.md) · [prompts.md](references/prompts.md) · [scaffold.md](references/scaffold.md) (SwiftUI) · [expo.md](references/expo.md) (Expo) · [app-build.md](references/app-build.md) · [demo.md](references/demo.md) |
| 7 | Monetization + high-converting onboarding + paywalls | ▶ | [conversion.md](references/conversion.md) · [monetization.md](references/monetization.md) · [onboarding-paywalls.md](references/onboarding-paywalls.md) |
| 8 | Backend · ads attribution · localization (if chosen) | ▶ | [backend.md](references/backend.md) · [ads-attribution.md](references/ads-attribution.md) |
| 9 | Store assets (conversion-ordered) + App Store Connect to the chosen depth + website | ▶ | [conversion.md §5](references/conversion.md#5-the-app-store-page-that-converts) · [launch-assets.md](references/launch-assets.md) · [app-store-connect.md](references/app-store-connect.md) |
| 10 | **Completeness audit** (scope.md), CI/CD (if chosen), upload, attach build, review audit + conversion critique | ▶ | [scope.md §4](references/scope.md#4-docsfeaturesmd-and-the-completeness-audit-phase-10-gate) · [cicd.md](references/cicd.md) · [app-store-connect.md](references/app-store-connect.md) |
| 11 | Final report, to-do list, `LEARNINGS.md`, hand off to the PR loop | ⏸ | [pr-mode.md](references/pr-mode.md) |

Track phases with `mcp__ccd_turn__update_plan` (or TaskCreate outside the desktop app),
one step per phase, so the user can glance at progress from their phone.

## Rules that shape everything

**1. Everything that needs the user happens before "Go".** Every question, the permission
card, every login (`gh`, `rc`, `superwall`, `wrangler`, `supabase`, `rc setup apple` with
Apple 2FA), every Chrome sign-in (App Store Connect, Meta, TikTok), every `/mcp` auth, every
token paste. Claude **verifies each one with a real read** before moving on; "done" is never
taken on faith. Chrome work that doesn't need the user (App Privacy, Asset Library art,
compliance forms) runs later, unattended, on those sign-ins.

**2. One permission card is the standing grant.** In phase 3 the user ticks which action
groups may run automatically ([permissions.md](references/permissions.md)); the default
recommendation is everything the chosen modules need. That grant, recorded in `docs/RUN.md`,
**is** the approval for this run: pass `--apply` to the bundled scripts for granted groups
and don't ask again. Anything not granted goes on the to-do list, never into a mid-run
question. Hard lines no grant covers: typing passwords, 2FA codes, API tokens or payment
details; approving Claude's own permission prompts; spending beyond the cap; launching or
funding ads; submitting for review or releasing without the user's explicit word in chat;
deleting repos, apps or data the run didn't create.

**3. CLI and API first, Chrome last.** Order: the service's CLI (`rc`, `superwall`,
`superwall asc`, `wrangler`, `gh`, `fastlane`, `xcrun`), then the App Store Connect API
(`assets/scripts/asc.py`), then an MCP server, then Claude in Chrome. Chrome only where no
API exists: App Privacy, Asset Library art, compliance forms, Meta/TikTok dashboards,
Resolution Center. If Chrome disconnects mid-run, do the API route or put the item on the
to-do list; don't wait.

**4. Any tools, or none.** Research (Mobbin, Appllama, web, none), design skills, image
and video generation (Gemini, Sunra, local, none) and music (ACE-Step, silent, own track)
are chosen once and saved in the library. Every step has an equivalent for each choice
([research-sources.md](references/research-sources.md)). Never fail because a plugin is missing.

**5. Build a complete app, not a demo.** The size the user chose in phase 2
([scope.md](references/scope.md)) sets a feature floor that is written into
`docs/FEATURES.md` as a checklist. Every item gets built, wired, seeded and verified in
the simulator. No dead buttons, no "coming soon", no placeholder content, no screen that
is only a list. Phase 10 does not start until the completeness audit passes.

**6. The build stays green and you test it, not the user.** Compile after every feature,
then drive the real app in your **own** simulator (`<App> QA`). Never use the shared iPhone
17 simulator. Fix what you find. The only stop is the optional demo stop from the questions.

**7. Money is a hard line.** Generation APIs cost real money. Stay within the cap from the
permission card (default $0 extra: local renders, Blender, CC0 assets, ACE-Step). Never buy,
never enter payment details, never launch ads.

**8. Never ask twice: the library.** `profile.json` (via `assets/scripts/profile.py`)
remembers identity, imprint data, review contact, ad-account IDs, last run's answers,
standing preferences and every shipped app. Use the redacted `summary` and `missing`
commands, pre-fill every card from it ("Same as last time"), ask for gaps once, write back
everything learned in phase 11. Each run needs fewer clicks than the last.

**9. Conversion is the product.** The funnel (store page → first win → onboarding →
paywall → day 1/day 7) gets more care than any feature. Each funnel screen is researched,
briefed ([prompts.md](references/prompts.md)), built, screenshotted, critiqued and
improved ([conversion.md](references/conversion.md)). The first win comes in **≤ 60 s and
≤ 8 taps, inside onboarding**, and QA measures it.

**10. Survive a long run.** Keep state on disk, not in context: `docs/PLAN.md` and
`docs/FEATURES.md` are checklists you tick as you go, `docs/RUN.md` holds IDs, grants and
the current phase. After a context compaction or restart, re-read those three files and
continue at the first unticked item. Run archives, uploads and long renders in the
background. Ask for keep-awake (`mcp__ccd_host__request_keep_awake`) at "Go".

**11. Git.** The first run writes to `main` of the new private repo: no branches, no PRs,
the user wants a finished app, not fourteen PRs to review. After phase 11 this inverts
permanently ([pr-mode.md](references/pr-mode.md)).

**12. Submission is the user's word.** Get everything to "Ready for Review", then stop.
The final message asks once: "Submit for review?" On an explicit yes in chat, submit with
`asc.py submit --apply --submit <versionId>` and watch it past Apple's binary check.

## Non-negotiables (architecture)

- **RevenueCat owns entitlements. Superwall owns presentation.** Superwall never transacts.
  Every purchase goes through a purchase controller (`RCPurchaseController` in Swift,
  `CustomPurchaseControllerProvider` in Expo).
- **Onboarding flow and paywall are separate**, with separate placements.
- **Every placement has a native fallback.** If Superwall hasn't presented within 4 s, show
  the native onboarding or paywall. Without the paywall fallback, free equals Pro.
- **Experiments ship in v1**: every tested price is its own product in the same
  subscription group, all attached to `pro`. The **retention price** only appears to people
  who are leaving (cancel, decline, lapsed), once per user.
- **Attach products to the entitlement.** Otherwise a purchase completes and Pro stays off.
- **No secrets in the binary.** Only public SDK keys go in the app (the Meta client token is one: it
  must be in Info.plist, see [ads-attribution.md](references/ads-attribution.md)). Provider keys live in
  Cloudflare/Supabase/GitHub secrets. The `.p8` and `config.json` are never printed or committed.
- **RevenueCat is driven with the `rc` CLI**, always with `--project-id`. Never change the
  default project; never use the RevenueCat MCP or a browser for it.
- **Every app website has Support, Privacy, Terms and an Imprint (Impressum)** from the
  library's real data, never placeholders. The app's Settings links to all four.
- **Store art is built from real captures.** No AI-drawn UI, phones fully visible or
  deliberately cropped, never cut off at the bottom.
- **The paywall shows** price, period, trial terms, auto-renew text, Restore, Terms and
  Privacy, and buys the plan that is selected (Guideline 2.1(b)).
- **Permission priming screens say "Continue"** and always lead to the system prompt (5.1.1(iv)).
- **Name the AI provider in an explicit consent before sending data to it** (5.1.2(i)).
- **App Privacy answers match the code, the SDKs, the policy and the privacy manifest**
  (5.1.2); `scripts/check_manifest.py` runs before every upload (ITMS-91064).
- **No background mode without a background feature** (2.5.4). Config plugins add them
  silently (expo-audio adds `audio` unless `enableBackgroundPlayback: false`). 
  `review_check.py app-json` and `review_check.py binary <archive>` run before every upload.
- **App previews are full-screen app captures**, captions only as text overlays (2.3.4).
  No device frame, no app-in-a-box on a coloured background, no logo/mascot end card,
  even if the user picked a framed look: that version goes to social media instead.
  `review_check.py preview` runs before every preview upload (asc.py does it for you).
- **No build reaches Apple untested on a real device** (2.1(a)). Before every upload:
  `review_check.py binary`, `check_manifest.py`, and `launch_check.py device`: a fresh install of the
  archived app on an iPhone on the newest iOS, once with tracking off. App Review uses the newest iOS on a
  fresh device; a crash there is a rejection and a lost week. After any rejection, download Apple's crash
  logs from the App Review page first and fix the real cause; don't guess.
- **Every rejection becomes a check.** When App Review rejects something, fix it, then add
  the cause to the App Review table in references/learnings.md and, where it can be
  detected, to `review_check.py` (with a test), so no later run hits it again.

## Where things live

- **Nothing personal lives in the skill folder or a generated repo.** The user's data home
  is `~/.one-shot-app/` (override with `ONE_SHOT_HOME`; see `assets/scripts/paths.py`):
  `config.json` (secrets and account keys, template `config.example.json`; read by
  scripts, never printed), `profile.json` (the library, managed by `profile.py`),
  `learnings.md` (their taste and history).
- Before publishing the skill itself, run `assets/scripts/package.py scan` and
  `scan --history`.
- `assets/scripts/setup.py`: first-run setup (`status`, `detect`, `set`, `secret`).
- `assets/scripts/preflight.py --modules …`: the phase-4 gate.
- `assets/scripts/asc.py`: App Store Connect API client (metadata, subscriptions, offers,
  preview/attachment uploads, build attach, guarded submit). Writes need `--apply`.
- `assets/expo/`: Expo templates (Monetise bridge, ads attribution, `release.sh --upload`).
- `assets/swift/`: SwiftUI templates (RC purchase controller, paywall gate, onboarding presenter).
- Every generated repo gets `CLAUDE.md` (PR-loop rule), `LEARNINGS.md`, `docs/SPEC.md`,
  `docs/FEATURES.md`, `docs/DESIGN.md`, `docs/PLAN.md`, `docs/RUN.md`, `docs/DECISIONS.md`,
  and `store/` (metadata, privacy answers, review notes, `POST_LAUNCH.md`). Review contact
  exports stay in an ignored `review_information/` directory.
