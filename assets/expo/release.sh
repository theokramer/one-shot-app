#!/bin/bash
# Copy to scripts/release.sh in the app repo. Archive, check, export and upload an Expo iOS build.
# Usage: release.sh --upload [--archive PATH] [--metadata VERSION]
#   --metadata VERSION  also push store/fastlane metadata + screenshots with fastlane deliver
# The run's "App Store Connect" grant (docs/RUN.md) covers this. It never submits for review.
set -euo pipefail
if [[ ${1:-} != --upload ]]; then
  echo "Usage: release.sh --upload [--archive PATH] [--metadata VERSION]" >&2
  exit 2
fi
shift
AR=
META_VERSION=
while [[ $# -gt 0 ]]; do
  case $1 in
    --archive) AR=$2; [[ $AR == /* ]] || AR=$PWD/$AR; shift 2 ;;
    --metadata) META_VERSION=$2; shift 2 ;;
    *) echo "Unknown argument: $1" >&2; exit 2 ;;
  esac
done
cd "$(dirname "$0")/.."
umask 077
CFG=${ONE_SHOT_HOME:-$HOME/.one-shot-app}/config.json
RELEASE_TMP=$(mktemp -d)
trap 'rm -rf -- "$RELEASE_TMP"' EXIT
python3 - "$CFG" > "$RELEASE_TMP/config" <<'PY'
from pathlib import Path
import json
import re
import sys
config = json.loads(Path(sys.argv[1]).read_text())
asc = config["appStoreConnect"]
key_path = str(Path(asc["privateKeyPath"]).expanduser().resolve(strict=True))
for value in (asc["keyId"], asc["issuerId"], config["developer"]["appleTeamID"]):
    if not re.fullmatch(r"[A-Za-z0-9-]+", value):
        raise SystemExit("Invalid signing identifier")
    print(value)
if "\n" in key_path or "\r" in key_path:
    raise SystemExit("Unsupported key path")
print(key_path)
PY
{
  IFS= read -r KEY
  IFS= read -r ISSUER
  IFS= read -r TEAM
  IFS= read -r P8
} < "$RELEASE_TMP/config"
AUTH=(-allowProvisioningUpdates -authenticationKeyPath "$P8" -authenticationKeyID "$KEY" -authenticationKeyIssuerID "$ISSUER")
if [[ -z $AR ]]; then
  shopt -s nullglob
  workspaces=(ios/*.xcworkspace)
  if [[ -z ${APP:-} ]]; then
    [[ ${#workspaces[@]} -eq 1 ]] || { echo "Specify the exact workspace with APP" >&2; exit 2; }
    APP=$(basename "${workspaces[0]}" .xcworkspace)
  fi
  [[ -d ios/$APP.xcworkspace && $APP != */* ]] || { echo "Invalid workspace" >&2; exit 2; }
  AR=$RELEASE_TMP/build.xcarchive
  LOG=$RELEASE_TMP/archive.log
  xcodebuild -workspace "ios/$APP.xcworkspace" -scheme "$APP" -configuration Release \
    -destination generic/platform=iOS -archivePath "$AR" \
    DEVELOPMENT_TEAM="$TEAM" CODE_SIGN_STYLE=Automatic "${AUTH[@]}" archive > "$LOG" 2>&1 || true
  APPDIR=$AR/Products/Applications/$APP.app
  if [[ ! -d $APPDIR ]]; then
    grep -E "error:|BUILD FAILED" "$LOG" | tail -20 >&2
    echo "Archive failed (full log removed with the temp dir; re-run xcodebuild to see it)" >&2
    exit 1
  fi
  # Superwall's libcel xcframework makes the end of `archive` fail with a signature collision
  # before the archive Info.plist is written. The .app is complete and signed: write the plist.
  if [[ ! -f $AR/Info.plist ]]; then
    BUNDLE=$(/usr/libexec/PlistBuddy -c "Print :CFBundleIdentifier" "$APPDIR/Info.plist")
    V=$(/usr/libexec/PlistBuddy -c "Print :CFBundleShortVersionString" "$APPDIR/Info.plist")
    BN=$(/usr/libexec/PlistBuddy -c "Print :CFBundleVersion" "$APPDIR/Info.plist")
    SIGNER=$(codesign -dvv "$APPDIR" 2>&1 | sed -n 's/^Authority=\(Apple .*\)/\1/p' | head -1)
    cat > "$AR/Info.plist" <<ARCHIVE_PLIST
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
<key>ApplicationProperties</key><dict>
<key>ApplicationPath</key><string>Applications/$APP.app</string>
<key>Architectures</key><array><string>arm64</string></array>
<key>CFBundleIdentifier</key><string>$BUNDLE</string>
<key>CFBundleShortVersionString</key><string>$V</string>
<key>CFBundleVersion</key><string>$BN</string>
<key>SigningIdentity</key><string>$SIGNER</string>
<key>Team</key><string>$TEAM</string>
</dict>
<key>ArchiveVersion</key><integer>2</integer>
<key>CreationDate</key><date>$(date -u +%Y-%m-%dT%H:%M:%SZ)</date>
<key>Name</key><string>$APP</string><key>SchemeName</key><string>$APP</string>
</dict></plist>
ARCHIVE_PLIST
    echo "Wrote the archive Info.plist (libcel signature collision is harmless)"
  fi
fi
[[ -f $AR/Info.plist ]] || { echo "A complete Xcode archive is required" >&2; exit 1; }
python3 - "$AR/Info.plist" "$TEAM" <<'PY_CHECK_ARCHIVE'
import json
import plistlib
from pathlib import Path
import sys
app = json.loads(Path("app.json").read_text())["expo"]["ios"]
with Path(sys.argv[1]).open("rb") as archive:
    properties = plistlib.load(archive).get("ApplicationProperties", {})
if properties.get("CFBundleIdentifier") != app["bundleIdentifier"] or properties.get("Team") != sys.argv[2]:
    raise SystemExit("Archive does not match this project's app bundle and signing team")
PY_CHECK_ARCHIVE
# Stop before upload if a privacy manifest would turn the version into "Invalid Binary"
# (ITMS-91064). Copy assets/scripts/check_manifest.py to scripts/ next to this file.
python3 scripts/check_manifest.py "$AR"
# Stop before upload on undeclared background modes (Guideline 2.5.4: expo-audio adds "audio"
# by default). Copy assets/scripts/review_check.py to scripts/ too. A real background feature
# is passed with REVIEW_ALLOW="--allow audio" and shown in the review notes.
python3 scripts/review_check.py app-json app.json
python3 scripts/review_check.py binary "$AR" ${REVIEW_ALLOW:-}
# Guideline 2.1(a): prove the archived app survives a fresh launch before Apple sees it. The archive is
# development-signed, so it installs on a registered iPhone; use one on the newest iOS (App Review does).
# Copy assets/scripts/launch_check.py to scripts/. LAUNCH_DEVICE=<id from `xcrun devicectl list devices`>,
# or LAUNCH_SIM="<simulator>" with a Release simulator build in LAUNCH_SIM_APP when no phone is connected.
BUNDLE_ID=$(python3 -c 'import json;print(json.load(open("app.json"))["expo"]["ios"]["bundleIdentifier"])')
if [[ -n ${LAUNCH_DEVICE:-} ]]; then
  python3 scripts/launch_check.py device "$(ls -d "$AR"/Products/Applications/*.app | head -1)" "$BUNDLE_ID" "$LAUNCH_DEVICE"
elif [[ -n ${LAUNCH_SIM:-} && -n ${LAUNCH_SIM_APP:-} ]]; then
  python3 scripts/launch_check.py sim "$LAUNCH_SIM_APP" "$BUNDLE_ID" "$LAUNCH_SIM"
else
  echo "No launch test: set LAUNCH_DEVICE (preferred) or LAUNCH_SIM + LAUNCH_SIM_APP. Refusing to upload an untested build." >&2
  exit 1
fi

# ExportOptions uses Apple's upload destination, so there is no persistent key copy.
cat > "$RELEASE_TMP/ExportOptions.plist" <<PLIST
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>method</key><string>app-store-connect</string>
  <key>destination</key><string>upload</string>
  <key>teamID</key><string>$TEAM</string>
  <key>signingStyle</key><string>automatic</string>
  <key>uploadSymbols</key><true/>
  <key>manageAppVersionAndBuildNumber</key><false/>
</dict>
</plist>
PLIST
if ! xcodebuild -exportArchive -archivePath "$AR" -exportPath "$RELEASE_TMP/export" \
  -exportOptionsPlist "$RELEASE_TMP/ExportOptions.plist" "${AUTH[@]}" 2>&1 | tee "$RELEASE_TMP/export.log"; then
  if grep -q "Cloud signing permission error" "$RELEASE_TMP/export.log"; then
    echo "The App Store Connect API key in config.json may not use cloud signing (it needs the Admin role)." >&2
    echo "Point appStoreConnect.keyId/privateKeyPath at an Admin key, or raise this key's role in Users and Access -> Integrations." >&2
  fi
  exit 1
fi
echo "Uploaded. Attach it with: asc.py attach-build --apply <appStoreVersionId> <buildNumber>"

if [[ -n $META_VERSION ]]; then
  BUNDLE=$(python3 -c "import json;print(json.load(open('app.json'))['expo']['ios']['bundleIdentifier'])")
  python3 - "$KEY" "$ISSUER" "$P8" > "$RELEASE_TMP/key.json" <<'PY_KEY'
import json, sys
print(json.dumps({"key_id": sys.argv[1], "issuer_id": sys.argv[2], "key": open(sys.argv[3]).read(), "in_house": False}))
PY_KEY
  (cd store && LANG=en_US.UTF-8 LC_ALL=en_US.UTF-8 fastlane deliver --api_key_path "$RELEASE_TMP/key.json" \
     --app_identifier "$BUNDLE" --app_version "$META_VERSION" --metadata_path fastlane/metadata \
     --screenshots_path fastlane/screenshots --skip_binary_upload --overwrite_screenshots --force \
     --submit_for_review false --automatic_release false --precheck_include_in_app_purchases false \
     --run_precheck_before_submit false)
fi
