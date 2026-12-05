# Implementation guidance

Read this before phase 1. Keep user-specific preferences, accounts and history in the
local data home; load only the portions needed for the current task.

Where new learnings go at the end of a run (phase 11):
- about **this user** (taste, accounts, their apps): `~/.one-shot-app/learnings.md` and the
  library (`profile.py add-pref`)
- about **one app**: that repo's `LEARNINGS.md`
- **general and reusable by anyone**: here, written without names, IDs or paths

## Default design guidance (saved preferences can override this)

- Make the design decisions yourself; ask only about permission, money, naming and legal data.
- Premium and real, never "AI-generated looking": real captures, licensed 3D (Poly Haven
  CC0, ABO CC BY 4.0, MPFB/MakeHuman CC0 for people, rendered in Blender), never stick
  figures. Check faces and motion frame by frame.
- One viral, shareable feature per app; more depth than competitors around one clear centre.
- Store art and videos follow [launch-assets.md](launch-assets.md); onboarding and paywalls
  follow [conversion.md](conversion.md).
- Ask before any spend; never submit for review, spend or launch ads without an explicit OK.


## App Review checks

| Guideline | Check | Rule |
|---|---|---|
| 5.1.1(iv) | Permission priming | One "Continue" button that always leads to the system prompt |
| 2.1(b) | Selected subscription matches the purchase | Test that the selected plan is the one purchased; the legal text follows the selected plan |
| 5.1.2 | Privacy declarations and tracking consent | Labels = code = manifest = policy. ATT only with real tracking SDKs |
| 1.3 | Kids-category SDK suitability | No Kids category with any analytics or ads SDK |
| 2.3.2 | Clear paid-feature descriptions | Description lists free vs Pro, trial, renewal, Terms/Privacy |
| 3.1.2 | (rule) | Paywall: price, period, trial, auto-renew, Restore, Terms, Privacy |
| 5.1.2(i) | (proactive) | Explicit consent naming the AI provider before sending user data |
| 4.3 | (risk) | Two similar apps on one account. Check the library's `apps` for overlap before naming a new one |
| 2.1(a) | Crashed on launch on the reviewer's iPhone (newest iOS), never in the simulator (real rejection) | Meta SDK without `FacebookClientToken` in Info.plist (token set at runtime from a server) aborted the app when it became active. Token in the plugin config; `review_check.py binary`; `launch_check.py device` on a real iPhone on the newest iOS, fresh install, before upload. Read Apple's attached crash logs (App Review page → Download) before guessing |
| 2.5.4 | `UIBackgroundModes: audio` with no background audio (real rejection) | expo-audio's plugin enables background playback by default: set `enableBackgroundPlayback: false` (and recording). Only keep a mode the app really uses in the background. `review_check.py app-json` + `binary` |
| 2.3.4 | Preview showed the app in a rounded frame on a branded background (real rejection) | Full-screen screen captures only; captions as text overlays; closing caption over app footage, not a logo card. `review_check.py preview` |
| 2.3.2 | Description names every plan period that is submitted (found before review) | A paywall variant sold a monthly plan while the description said "weekly or yearly". List each period of every subscription added to the review, or leave unused products out of the review |

The ASC API shows submission history but **not** the rejection text. That lives in
Resolution Center / each app's History page (🌐), which goes back about 180 days. Use only review correspondence supplied or authorized for the current app; do not search
unrelated chat logs.


## App Store Connect

- App records: only through `rc setup apple` (Apple ID + 2FA by the user). It also makes the
  In-App Purchase key and the ASC key for RevenueCat. If it fails halfway, a key may be left
  over and count toward Apple's limit, so reuse or revoke it.
- Resubmitting after a rejection: the review submission is `UNRESOLVED_ISSUES`; its rejected
  version item can't be deleted and no items can be added, so submitting answers "Version is
  not ready to be submitted yet" forever. PATCH each `REJECTED` reviewSubmissionItem with
  `resolved: true`, then PATCH the same submission `submitted: true` (`asc.py submit` does it).
- `exportArchive` failing with "Cloud signing permission error" + `No signing certificate
  "iOS Distribution" found` means the API key used for upload can read ASC but may not use
  cloud-managed distribution certificates (it needs the **Admin** role, or the cloud
  signing access on the key). Reads keep working, so it looks like a signing problem.
  Upload with an Admin key (same issuer ID for every key on the account) or raise the
  key's role in Users and Access → Integrations; `release.sh` prints this when it happens.
- `GET /v1/appStoreVersions/{id}/app` answers 403 FORBIDDEN_ERROR ("The relationship 'app' has no
  allowed operations defined"), even for Admin keys. Get the app id with
  `GET /v1/appStoreVersions/{id}?include=app` (`asc.py version_app`). A bare 403 is not a key problem.
- The first subscription has to go in with an app version
  (`FIRST_SUBSCRIPTION_MUST_BE_SUBMITTED_ON_VERSION`).
- Subscriptions need a review screenshot, or they stay "Missing Metadata".
- fastlane deliver: `LANG=en_US.UTF-8`, an inline key JSON, `socialMedia` in the age-rating
  JSON.
- Asset Library (header/search art) and App Privacy only work in the web UI. The language
  dropdown adds a new language if you click one row too low.
- Product Page Optimization only opens after launch. Custom product pages work before.
- Screenshot sets are moving to an "asset library" model (API 4.5+). If a set endpoint
  answers oddly, read the current docs.
- Read existing storefront availability and show the exact additions and removals for
  approval before applying them. Preserve unrelated exclusions and future-territory settings.
  Use the ordinary [App Store availability workflow](https://developer.apple.com/help/app-store-connect/manage-your-apps-availability/manage-availability-for-your-app-on-the-app-store/)
  unless the user has separately approved a pre-order.
- The store name limit is 30 characters, including the ": benefit" part. Check the length of
  every name option before offering it, in every language.
- Adding an `appInfoLocalization` auto-creates the matching `appStoreVersionLocalization`, so
  a follow-up POST for the version text returns 409. Read, then PATCH.
- Copyright (`appStoreVersions.copyright`) and Content Rights (web UI → App Information) are
  easy to miss and block submission. Set both in the baseline.
- Upload screenshots and previews through Product Page Information, Asset Library, or a
  supported API. A custom product page stays separate. To switch the default screenshot
  set, change the placements on the default page and keep existing library assets.
  [Apple's asset guide](https://developer.apple.com/help/app-store-connect/manage-app-information/manage-your-app-store-assets)
  covers uploads, placements, and poster frames.
- Win-back offers and offer codes need an **approved** subscription (409
  `NON_APPROVED_SUBSCRIPTION`; win-back `startDate` must also be at least two days out).
  Promotional offers can be created before review. Queue the rest for launch day.
- Subscription review screenshot: one real capture of the paywall, uploaded to every
  product (`superwall asc screenshots upload <file> --subscription <id>`).
- The App Review contact phone/name has to be real; take it from config or put it on the
  to-do list.

## RevenueCat / Superwall

- `rc` CLI only, `--project-id` always, never switch the default project. "Offering has no
  attached paywall" from `rc offerings verify` is expected.
- Apple server notifications → RevenueCat (V2): `rc setup apple` may leave the routes
  unset. Check both Production and Sandbox with the user. For an approved direct setup,
  configure both in App Store Connect. If a route already has a consumer, agree on forwarding
  before changing it. Follow the [RevenueCat setup guide](https://www.revenuecat.com/docs/platform-resources/server-notifications/apple-server-notifications)
  and keep the URL out of chat and logs.
- `rc` subcommand `--help` can print the root help. Find flags from the error messages
  (`--store-id is required`, `app ID is required`) or `rc schema`; grants and attaches take
  positional IDs (`rc customers grant <customer> <entitlement> --duration weekly`).
- Superwall paywall-as-code folders must be kebab-case (`superwall/paywalls/my-paywall`);
  folders with underscores are not discovered. `campaigns placements create` needs `--yes`.
- Superwall paywall: keep the CTA visible above the fold (sticky actions bar), and compute
  "Save X %" against twelve monthly payments, not weekly × 52 (a 90 %+ badge reads as a trick).
- A test device that never logs in to RC with its own app user ID breaks server-side Pro
  checks. Call `Purchases.logIn(deviceId)` before the first server call.
- Superwall paywall-as-code works (`superwall create`, `npx superwall@latest publish`).
  Native fallback after 4 s.
- Expo: avoid dependency-array loops involving `useUser().update`; use stable refs.

## Build / tooling

- The Superwall libcel signature collision on archive is harmless: write the archive
  `Info.plist` by hand (the release script does).
- The Apple **team** ID (ASC → Membership) ≠ the personal ID shown on the signing certificate.
- Keep ≥ 15 GB free disk. Clear the app's DerivedData and old recordings. Check free disk
  space and memory pressure before heavy jobs. Generate music and archive sequentially
  to avoid concurrent swap growth.
- Simulator Release builds: `CODE_SIGNING_ALLOWED=NO` strips the keychain entitlement, so
  secure storage fails and every API call looks "offline". Use `CODE_SIGN_IDENTITY=-
  CODE_SIGNING_REQUIRED=NO`. Map only network failures to "offline" in the API client.
- `expo run:ios` re-runs `pod install` without a UTF-8 locale and dies on CDN hiccups. Export
  `LANG=en_US.UTF-8`, run `pod install` once yourself, then build with `xcodebuild`.
- A Debug build without expo-dev-client asks Metro on port 8081. For another port, set
  `xcrun simctl spawn '<SIMULATOR_UDID>' defaults write '<BUNDLE_ID>' RCT_jsLocation '127.0.0.1:<PORT>'`
  and relaunch the app on that simulator.
- Don't copy `node_modules` (or `.git`) from another project to save time; it breaks module
  resolution. Do a clean install.
- `expo-secure-store` adds `NSFaceIDUsageDescription` unless configured with
  `faceIDPermission: false`; prebuild never removes keys, so rebuild with `--clean`.
- Simulator taps get dropped while an archive saturates the CPU. Capture screenshots and
  videos when no build is running, and screenshot after each step.
- Cloudflare's bot protection answers 403 to Python's default `urllib` user agent; scripts
  that call the app's Worker must send their own `User-Agent`.
- LLM output: strip markdown emphasis (`*word*`) from every string server-side before it
  reaches chat bubbles or notifications.
- Expo Router: after onboarding, `replace('/')` and then `push` the first detail screen, so
  the back button returns to the tabs.
- Simulator: your own named device; tap delivery can hang (reboot it); the shared iPhone 17
  belongs to other sessions.
- Gemini: images `gemini-3-pro-image` / `gemini-3.1-flash-image`, video
  `gemini-omni-1.2-flash` via `POST /v1beta/interactions` with
  `response_format {type: 'video', …}` (~$0.42 per 6 s 720p clip), translation
  `gemini-2.5-flash`. A 429 "spending cap" means the user raises the cap in Google Cloud.
  A Gemini *subscription* (AI Pro, Edu) does not fund the API.
- Free commercial-use data: Open-Meteo's free tier is **non-commercial** (needs a key for
  commercial use); OpenStreetMap is ODbL (attribution).
- Auto mode blocks searching the disk for `.p8` / key files. Use the paths in config.json
  and never hunt for keys in other projects.

## Ads

- Meta rejects the iPhone Store ID before launch; TikTok won't register an app before
  launch. Wire everything with server-provided IDs, and finish the rest on launch day
  (`POST_LAUNCH.md`).
- Claude never types tokens or payment details, even with permission. Hand the user the
  exact field.
- Ad SDKs mean App Privacy has tracking = yes, plus an ATT prompt.

## Paywalls with three plans felt crowded and needed scrolling
A run shipped yearly + monthly + weekly on every paywall, plus four perks and a three-step
trial timeline. On a 6.1" phone the plans and CTA fell below the fold. Rule now: exactly
two plans (yearly + weekly or yearly + monthly), at most three one-line perks, a two-row
timeline, and the whole paywall fits one screen without scrolling (tiny devices excepted).
See [conversion.md §3](conversion.md#3-paywalls-that-convert-and-pass-review).

## "Invalid Binary" from an empty tracking-domain list (twice)
Two apps with the Meta + TikTok SDKs set `NSPrivacyTracking: true` with an empty
`NSPrivacyTrackingDomains`. The upload passed and the build showed VALID, but after
submitting, the version flipped to "Invalid Binary" with ITMS-91064, which Apple explains
only by email. One run then rebuilt without effect, because `expo prebuild` does not
overwrite an existing `PrivacyInfo.xcprivacy`. Now `ep1.facebook.com` is listed, prebuild
runs with `--clean`, and `assets/scripts/check_manifest.py` runs inside `release.sh`, so
the release stops before uploading a build that would fail this way.

## Data-heavy apps: photo and place quality is the product
A neighborhood app pulled Wikimedia Commons photos by geosearch. Untreated, the "best" photos were food, interiors,
metro ceilings, chandeliers and festival decorations. What worked: the place's own Wikidata/Wikipedia lead image first,
then ranking by Commons quality labels and street/view words in many languages, filters on title/description/categories,
one photo per near-duplicate series, and a last-pass filter at publish time (file names) so fixes don't need refetching.
Wikimedia returns 429 to vague User-Agents: send a descriptive UA with a real contact URL and pace requests.
Place lists from OSM need ranking toward well-known areas (suburb/quarter + Wikipedia/Wikidata) or micro-areas crowd
out the names people search for.

## Expo SDK 58 on Xcode 26.0.x: Hermes GC crash from off-thread JS actor jobs
Random SIGSEGV in HadesGC::markRoots (iOS 26). expo-modules-jsi's global JavaScriptActor executor ran resumed async
jobs on whatever thread resumed them. Fix (patch-package): send off-thread jobs through the runtime's scheduler
(register it when the Scheduler is created), fall back to the JS thread's run loop. Verify with repeated fresh launches.

## QA when the simulator panel isn't approved
A QA-only route enabled by a build-time flag (EXPO_PUBLIC_QA=1) plus `simctl launch … -qaUrl "/qa?…"` (read via
React Native Settings) seeds state and opens any screen without the custom-scheme "Open in …?" prompt that blocks
`simctl openurl`. Never ship that build; the route is inert without the flag.

## Asset Library art
Header art: PNG only, 3840×1646, key content inside the 1646×661 safe area at (1097,493). Search art: 3:2,
safe area 2168×1030 at (836,765). Put the message in the safe area; let screenshots bleed at the edges.

## Free Cloudflare Workers can't do heavy per-request processing
~10 ms CPU per request. Building data on demand (parsing MBs of Overpass JSON) belongs on the device or in a pipeline.
