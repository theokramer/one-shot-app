# Scope: how big the app is, and proving it's complete

The most common way a one-shot disappoints: a beautiful onboarding and paywall in front of
an app with three thin screens. This file sets the size the user picked, turns it into a
feature checklist, and gates the store phase on a completeness audit.

---

## 1. The size question (asked in phase 2, card 1)

```jsonc
{ "header": "App size", "multiSelect": false,
  "question": "How complete should v1 be?",
  "options": [
    { "label": "Complete v1 (Recommended)", "description": "A real product: 10–16 screens, every tab fully featured, history and stats, reminders, streaks, search, share, widget, settings that all work. ~6–10 h." },
    { "label": "Flagship", "description": "Everything in Complete, plus a second signature feature, interactive widgets, Live Activity or Shortcuts where they fit, deeper content and polish. ~10–16 h." },
    { "label": "Focused MVP", "description": "The core loop done brilliantly: 5–8 screens, onboarding, paywall, settings. Fastest to review. ~3–5 h." } ] }
```

"Same as last time" goes on the saved `menuDefaults.size` when there is one. The times
are for the build phases; store assets add 1–3 h depending on store depth.

## 2. The feature card (phase 2, right after the size)

Don't ask the user to invent features. From the pitch, the research and the size, **propose
them**, then let them tick:

1. Write a candidate list of 8–16 concrete features for this app (not categories: "Snap a
   leaf, get a diagnosis with a care plan", not "AI features"). Mark which ones the size
   tier already includes (§3) and which are extras.
2. Ask one `multiSelect` card with the **4 strongest extras** that aren't in the tier
   floor, recommended ones first. The user can add their own via "Other".
3. Everything in the floor is built anyway; say so in one line above the card ("Complete v1
   already includes: history, reminders, streaks, search, widget, export…").

```jsonc
{ "header": "Extras", "multiSelect": true,
  "question": "Which of these should v1 also have? (The <tier> basics are included anyway.)",
  "options": [
    { "label": "<feature A> (Recommended)", "description": "<what the user sees, one line; why it lifts retention or conversion>" },
    { "label": "<feature B>", "description": "…" },
    { "label": "<feature C>", "description": "…" },
    { "label": "<feature D>", "description": "…" } ] }
```

## 3. The feature floor per tier

Every item applies where it makes sense for the app. Skipping one needs a line in
`docs/DECISIONS.md` saying why it doesn't fit this app (not "time").

### Focused MVP
- The core loop end to end, with the first win inside onboarding (≤ 60 s, ≤ 8 taps).
- 5–8 screens: home with a clear next step, the core action, a result/detail view, a
  history or library list, settings, onboarding, paywall.
- Create, edit and delete for everything the user makes. Undo or confirm on delete.
- Designed empty, loading and error states on every list and network call.
- Local persistence; data survives a relaunch.
- One reminder notification tied to the loop (if the app has a habit).
- Settings: restore purchases, manage subscription, notifications, support, privacy,
  terms, imprint, rate the app, delete my data.
- Dark mode, Dynamic Type, VoiceOver labels, haptics on key actions.

### Complete v1 (default): everything above, plus
- 10–16 screens. **Every tab is a real feature with depth**, not a list and a detail.
- Progress: stats or insights screen with at least one chart, streaks, milestones.
- History with search and filters; sort where lists grow long.
- A content library or templates that give a new user something to do right away,
  with **real content in volume** (e.g. 40+ items for a catalog app, 20+ for a
  template/program app), written for the app, not lorem ipsum.
- Smart notifications: scheduled from the user's own plan, with a settings screen.
- Share: a beautiful share card/image of a result (the viral moment), plus export
  (CSV/PDF/image as fits).
- A home-screen widget (WidgetKit; Expo via a config plugin) showing the next step or streak.
- Onboarding personalisation that visibly changes the home screen.
- Pro features that feel worth paying for, each gated with the right paywall placement.
- Micro-interactions: transitions between screens, a celebration on the first win and on
  milestones, skeletons instead of spinners.
- Review prompt (`SKStoreReviewController`) after a success moment, never on launch.
- Deep links into the main screens (used by notifications and the widget).

### Flagship: everything above, plus
- A **second signature feature** that would be the headline of a competitor.
- Interactive widgets (iOS 17 buttons) and a lock-screen widget.
- A Live Activity, App Intents / Shortcuts / Siri, or Spotlight indexing, whichever fits.
- iCloud sync (CloudKit / SwiftData) or account sync when a backend is chosen.
- Achievements or levels, with a gallery screen.
- Deeper content (2× the Complete volume), richer stats (week/month/all-time, comparisons).
- An "aha" visual: custom illustrations, a mascot reacting to progress, or 3D/Skia effects.
- iPad-friendly layout if the stack allows it cheaply.

## 4. `docs/FEATURES.md` and the completeness audit (phase-10 gate)

In phase 5, write `docs/FEATURES.md`: one checkbox per feature (floor + extras), each
with the screen(s), the free/Pro split and **how QA proves it** (the taps and what must
appear). Tick an item only after you have seen it work in the simulator.

```markdown
- [ ] History with search — Screens: History, Detail · Free · QA: seed 30 entries, search "fern" → 3 results, open one
```

Before phase 10 (upload), run the audit on a **fresh install** in `<App> QA`, and paste
the result into `docs/RUN.md`:

1. Every box in `FEATURES.md` is ticked and its QA step passes again now.
2. Tap every control on every screen. Nothing is dead, nothing says "coming soon", no
   placeholder text, no `TODO` in the source (`grep -rn "TODO\|Coming soon\|lorem" src app`).
3. Every list has its empty state and its seeded state; every network call has an
   offline/error state (turn the network off once).
4. Free user: every Pro gate shows the right paywall; after a sandbox/StoreKit purchase,
   every gate opens. Restore works.
5. Kill and relaunch: data, settings and Pro state survive.
6. Notifications, widget and deep links open the right screen.
7. Count: screens reached ≥ the tier's minimum; content volume ≥ the tier's minimum.
8. Every chosen language: walk the main flows in that locale; no clipped or English strings.

Anything that fails is fixed now, then the audit is re-run. If something truly can't be
built (an Apple entitlement that needs approval, a provider that's down), it is removed
cleanly from the UI, noted in `DECISIONS.md`, and named in the final report. Never ship a
visible stub.
