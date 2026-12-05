#!/usr/bin/env python3
"""App Store Connect API client for one-shot runs. Reads the key from ~/.one-shot-app/config.json
and never prints it.

    asc.py call GET  /v1/apps?filter[bundleId]=com.x.y
    asc.py call --apply POST /v1/winBackOffers '{"data": {...}}'        (FULL=1 for untruncated output)
    asc.py attach-build --apply <appStoreVersionId> <buildNumber> [--app <appId>]   # waits for VALID, then attaches
    asc.py upload-preview --apply <file.mp4> <appStoreVersionId> <locale> [--type IPHONE_67] [--frame 00:00:03:00]
    asc.py upload-review-attachment --apply <file> <appStoreVersionId>
    asc.py app-id <bundleId>
    asc.py submit --apply --submit <appStoreVersionId>   # ONLY after the user said "submit" in chat

Writes require --apply (the run's App Store Connect grant in docs/RUN.md). Deletes are limited to
replaceable assets and draft review items. Submission additionally requires --submit, which the
skill passes only when the user explicitly asks to submit. Release requests are always refused.
Needs: python3 -m pip install --user PyJWT cryptography
"""
from __future__ import annotations

import hashlib
import json
import os
import pathlib
import sys
import time
import urllib.error
import urllib.request
from urllib.parse import urlsplit
import re


import sys as _sys, pathlib as _pl
_sys.path.insert(0, str(_pl.Path(__file__).resolve().parent))
import paths  # noqa: E402
from http_safety import open_request  # noqa: E402
CFG = paths.CONFIG
BASE = "https://api.appstoreconnect.apple.com"
_tok: tuple[str, float] | None = None


def token() -> str:
    global _tok
    if _tok and _tok[1] > time.time() + 60:
        return _tok[0]
    import jwt

    c = json.loads(CFG.read_text())["appStoreConnect"]
    now = int(time.time())
    t = jwt.encode({"iss": c["issuerId"], "iat": now, "exp": now + 1100, "aud": "appstoreconnect-v1"},
                   pathlib.Path(os.path.expanduser(c["privateKeyPath"])).read_text(),
                   algorithm="ES256", headers={"kid": c["keyId"], "typ": "JWT"})
    _tok = (t, now + 1100)
    return t


WRITE_RESOURCES = {
    # listing, version, review
    "ageRatingDeclarations", "appInfos", "appInfoLocalizations", "appStoreVersions",
    "appStoreVersionLocalizations", "appStoreReviewDetails", "appStoreReviewAttachments",
    "appScreenshotSets", "appScreenshots", "appPreviewSets", "appPreviews", "apps",
    "appCustomProductPages", "appCustomProductPageVersions", "appCustomProductPageLocalizations",
    "appEncryptionDeclarations", "appPriceSchedules", "appAvailabilities", "appAvailabilitiesV2",
    "appStoreVersionPhasedReleases", "appEvents", "appEventLocalizations",
    # subscriptions and in-app purchases
    "subscriptionGroups", "subscriptionGroupLocalizations", "subscriptions", "subscriptionLocalizations",
    "subscriptionPrices", "subscriptionAvailabilities", "subscriptionIntroductoryOffers",
    "subscriptionAppStoreReviewScreenshots", "subscriptionImages",
    "subscriptionPromotionalOffers", "subscriptionOfferCodes", "subscriptionOfferCodeCustomCodes",
    "subscriptionOfferCodeOneTimeUseCodes", "winBackOffers",
    "inAppPurchasesV2", "inAppPurchaseLocalizations", "inAppPurchasePriceSchedules",
    "inAppPurchaseAvailabilities", "inAppPurchaseAppStoreReviewScreenshots",
    # TestFlight
    "betaGroups", "betaAppLocalizations", "betaAppReviewDetails", "betaBuildLocalizations",
    "buildBetaDetails", "builds",
    # draft review submissions (adding/removing items; submitting needs --submit)
    "reviewSubmissions", "reviewSubmissionItems",
}
# Deletes are limited to things the run creates and replaces.
DELETE_RESOURCES = {
    "appScreenshots", "appScreenshotSets", "appPreviews", "appPreviewSets",
    "appStoreReviewAttachments", "reviewSubmissionItems", "subscriptionIntroductoryOffers",
    "subscriptionAppStoreReviewScreenshots", "subscriptionImages", "appCustomProductPages",
    "appEvents", "betaGroups",
}
NEVER = {"appStoreVersionReleaseRequests", "userInvitations", "users", "certificates", "profiles",
         "bundleIds", "devices", "apiKeys"}
SUBMIT = {"submit": False}


def check_request(method, path, body=None):
    parsed = urlsplit(path)
    if not re.fullmatch(r"/v1(?:/[a-zA-Z0-9_-]+)+", parsed.path) or parsed.netloc or parsed.scheme or parsed.fragment:
        raise SystemExit("Use a relative App Store Connect /v1 resource path")
    parts = parsed.path.split("/")
    if method == "GET":
        return
    if parts[2] in NEVER:
        raise SystemExit("This resource is never written by the skill")
    if parsed.query:
        raise SystemExit("Writes take no query string")
    if method == "DELETE":
        if parts[2] not in DELETE_RESOURCES or len(parts) != 4:
            raise SystemExit("Delete is limited to replaceable assets and draft review items")
        return
    if method not in {"POST", "PATCH"} or parts[2] not in WRITE_RESOURCES:
        raise SystemExit("This write is outside the store setup workflow")
    if len(parts) not in (3, 4) and not (len(parts) == 6 and parts[4] == "relationships"):
        raise SystemExit("This write is outside the store setup workflow")
    if parts[2] == "reviewSubmissions" and method == "PATCH":
        attrs = ((body or {}).get("data") or {}).get("attributes") or {} if isinstance(body, dict) else {}
        if attrs.get("submitted") and not SUBMIT["submit"]:
            raise SystemExit("Submitting for review needs --submit, and only after the user asked to submit")


def asc(method: str, path: str, body=None, ok=(200, 201, 204)):
    method = method.upper()
    if isinstance(body, str) and body:
        try:
            body = json.loads(body)
        except ValueError:
            raise SystemExit("Body must be JSON")
    check_request(method, path, body)
    if method == "GET" and body is not None:
        raise SystemExit("GET requests cannot send a body")
    data = json.dumps(body).encode() if isinstance(body, (dict, list)) else (body.encode() if body else None)
    req = urllib.request.Request(BASE + path, data=data, method=method.upper(),
                                 headers={"Authorization": "Bearer " + token(), "Content-Type": "application/json"})
    try:
        with open_request(req, timeout=120) as r:
            raw = r.read()
            return json.loads(raw) if raw else {}
    except urllib.error.HTTPError as e:
        msg = e.read().decode(errors="replace")
        if e.code in ok:
            return json.loads(msg) if msg else {}
        try:  # Apple's error code and detail say what is wrong; they never contain the key
            detail = "; ".join(f"{x.get('code')}: {x.get('detail')}" for x in json.loads(msg).get("errors", []))
        except ValueError:
            detail = ""
        raise SystemExit(f"App Store Connect request failed (HTTP {e.code}) {method} {path.split('?')[0]} {detail}".rstrip())


def version_app(version_id):
    """The app of a version. `GET /v1/appStoreVersions/{id}/app` answers 403 for API keys, so
    ask for the version with `include=app` (the relationship carries the app's id)."""
    v = asc("GET", f"/v1/appStoreVersions/{version_id}?include=app&fields[apps]=bundleId")
    return v["data"]["relationships"]["app"]["data"]["id"]


def rel(t, i):
    return {"data": {"type": t, "id": i}}


def upload_parts(ops, blob: bytes):
    for op in ops:
        destination = urlsplit(op["url"])
        if destination.scheme != "https" or not destination.hostname or destination.username or destination.password:
            raise SystemExit("Asset upload requires an HTTPS URL supplied by App Store Connect")
        q = urllib.request.Request(op["url"], data=blob[op["offset"]:op["offset"] + op["length"]], method=op["method"])
        for h in op.get("requestHeaders") or []:
            q.add_header(h["name"], h["value"])
        open_request(q, timeout=600).read()


def app_id(bundle):
    d = asc("GET", f"/v1/apps?filter[bundleId]={bundle}")["data"]
    return d[0]["id"] if d else None


def attach_build(version_id, number, app=None):
    if not app:
        app = version_app(version_id)
    for _ in range(90):
        d = asc("GET", f"/v1/builds?filter[app]={app}&filter[version]={number}")["data"]
        if d and d[0]["attributes"]["processingState"] == "VALID":
            asc("PATCH", f"/v1/appStoreVersions/{version_id}/relationships/build", rel("builds", d[0]["id"]))
            print("attached build", number)
            return
        if d and d[0]["attributes"]["processingState"] in ("FAILED", "INVALID"):
            raise SystemExit(f"build {number} is {d[0]['attributes']['processingState']}")
        time.sleep(30)
    raise SystemExit(f"timed out waiting for build {number}")


def upload_preview(path, version_id, locale, ptype="IPHONE_67", frame="00:00:03:00"):
    blob = pathlib.Path(path).read_bytes()
    locs = asc("GET", f"/v1/appStoreVersions/{version_id}/appStoreVersionLocalizations")["data"]
    loc = next((x["id"] for x in locs if x["attributes"]["locale"] == locale), None)
    if not loc:
        raise SystemExit(f"no {locale} localization on this version")
    sets = [s for s in asc("GET", f"/v1/appStoreVersionLocalizations/{loc}/appPreviewSets")["data"]
            if s["attributes"]["previewType"] == ptype]
    st = sets[0]["id"] if sets else asc("POST", "/v1/appPreviewSets", {"data": {
        "type": "appPreviewSets", "attributes": {"previewType": ptype},
        "relationships": {"appStoreVersionLocalization": rel("appStoreVersionLocalizations", loc)}}})["data"]["id"]
    for x in asc("GET", f"/v1/appPreviewSets/{st}/appPreviews")["data"]:  # replace, so re-runs don't stack
        asc("DELETE", f"/v1/appPreviews/{x['id']}")
    p = asc("POST", "/v1/appPreviews", {"data": {"type": "appPreviews", "attributes": {
        "fileName": os.path.basename(path), "fileSize": len(blob), "mimeType": "video/mp4",
        "previewFrameTimeCode": frame}, "relationships": {"appPreviewSet": rel("appPreviewSets", st)}}})["data"]
    upload_parts(p["attributes"]["uploadOperations"], blob)
    asc("PATCH", f"/v1/appPreviews/{p['id']}", {"data": {"type": "appPreviews", "id": p["id"], "attributes": {
        "uploaded": True, "sourceFileChecksum": hashlib.md5(blob).hexdigest()}}})
    for _ in range(40):
        s = asc("GET", f"/v1/appPreviews/{p['id']}")["data"]["attributes"].get("assetDeliveryState") or {}
        print(s.get("state"), s.get("errors") or "")
        if s.get("state") in ("COMPLETE", "FAILED"):
            return
        time.sleep(20)


def upload_review_attachment(path, version_id):
    blob = pathlib.Path(path).read_bytes()
    rd = asc("GET", f"/v1/appStoreVersions/{version_id}/appStoreReviewDetail")["data"]["id"]
    for x in asc("GET", f"/v1/appStoreReviewDetails/{rd}/appStoreReviewAttachments")["data"]:
        asc("DELETE", f"/v1/appStoreReviewAttachments/{x['id']}")
    a = asc("POST", "/v1/appStoreReviewAttachments", {"data": {"type": "appStoreReviewAttachments", "attributes": {
        "fileName": os.path.basename(path), "fileSize": len(blob)},
        "relationships": {"appStoreReviewDetail": rel("appStoreReviewDetails", rd)}}})["data"]
    upload_parts(a["attributes"]["uploadOperations"], blob)
    r = asc("PATCH", f"/v1/appStoreReviewAttachments/{a['id']}", {"data": {
        "type": "appStoreReviewAttachments", "id": a["id"],
        "attributes": {"uploaded": True, "sourceFileChecksum": hashlib.md5(blob).hexdigest()}}})
    print(r["data"]["attributes"].get("assetDeliveryState"))


def submit(version_id):
    """Create (or reuse) a draft review submission with this version, then submit it.
    If Apple answers "not ready" for long after a build was attached, remove the version item
    and add it again (that is what worked), then submit."""
    app = version_app(version_id)
    # After a rejection the submission sits in UNRESOLVED_ISSUES. Its rejected items can't be
    # removed ("already submitted") and nothing can be added; Apple only accepts it again once
    # each rejected item is marked resolved. Fix the issues (new build attached, media replaced,
    # notes updated) first, then resubmit the same submission.
    open_ = asc("GET", f"/v1/reviewSubmissions?filter[app]={app}&filter[state]=UNRESOLVED_ISSUES")["data"]
    if open_:
        sub = open_[0]["id"]
        for it in asc("GET", f"/v1/reviewSubmissions/{sub}/items")["data"]:
            if it["attributes"].get("state") == "REJECTED":
                asc("PATCH", f"/v1/reviewSubmissionItems/{it['id']}", {"data": {
                    "type": "reviewSubmissionItems", "id": it["id"], "attributes": {"resolved": True}}})
        r = asc("PATCH", f"/v1/reviewSubmissions/{sub}", {"data": {"type": "reviewSubmissions", "id": sub,
                                                                  "attributes": {"submitted": True}}})
        print("resubmitted", sub, r["data"]["attributes"].get("state"))
        return
    drafts = [s for s in asc("GET", f"/v1/reviewSubmissions?filter[app]={app}&filter[state]=READY_FOR_REVIEW")["data"]]
    sub = drafts[0]["id"] if drafts else asc("POST", "/v1/reviewSubmissions", {"data": {
        "type": "reviewSubmissions", "attributes": {"platform": "IOS"},
        "relationships": {"app": rel("apps", app)}}})["data"]["id"]
    items = asc("GET", f"/v1/reviewSubmissions/{sub}/items")["data"]
    for it in items:
        v = ((it.get("relationships") or {}).get("appStoreVersion") or {}).get("data") or {}
        if v.get("id") == version_id:
            asc("DELETE", f"/v1/reviewSubmissionItems/{it['id']}")
    asc("POST", "/v1/reviewSubmissionItems", {"data": {"type": "reviewSubmissionItems", "relationships": {
        "reviewSubmission": rel("reviewSubmissions", sub), "appStoreVersion": rel("appStoreVersions", version_id)}}})
    r = asc("PATCH", f"/v1/reviewSubmissions/{sub}", {"data": {"type": "reviewSubmissions", "id": sub,
                                                              "attributes": {"submitted": True}}})
    print("review submission", sub, r["data"]["attributes"].get("state"))


def opt(args, name, default=None):
    if name in args:
        i = args.index(name)
        v = args[i + 1]
        del args[i:i + 2]
        return v
    return default


def main():
    a = sys.argv[1:]
    apply = "--apply" in a
    SUBMIT["submit"] = "--submit" in a
    a = [arg for arg in a if arg not in ("--apply", "--submit")]
    if not a or a[0] in ("-h", "--help"):
        print(__doc__)
        return
    cmd, a = a[0], a[1:]
    write = cmd in {"attach-build", "upload-preview", "upload-review-attachment", "submit"} or (cmd == "call" and a and a[0].upper() != "GET")
    if write and not apply:
        raise SystemExit("This write requires --apply after approval")
    if cmd == "call":
        out = asc(a[0], a[1], a[2] if len(a) > 2 else None)
        s = json.dumps(out, indent=1)
        print(s if os.environ.get("FULL") else s[:6000])
    elif cmd == "app-id":
        print(app_id(a[0]))
    elif cmd == "attach-build":
        app = opt(a, "--app")
        attach_build(a[0], a[1], app)
    elif cmd == "upload-preview":
        t, f = opt(a, "--type", "IPHONE_67"), opt(a, "--frame", "00:00:03:00")
        # Guideline 2.3.4: no frames, device art or branded backgrounds in previews.
        import subprocess as _sp
        rc = _sp.run([sys.executable, str(pathlib.Path(__file__).with_name("review_check.py")), "preview", a[0]]).returncode
        if rc:
            raise SystemExit("preview failed review_check.py (see above); not uploading")
        upload_preview(a[0], a[1], a[2], t, f)
    elif cmd == "upload-review-attachment":
        upload_review_attachment(a[0], a[1])
    elif cmd == "submit":
        if not SUBMIT["submit"]:
            raise SystemExit("submit needs --submit, and only after the user asked to submit in chat")
        submit(a[0])
    else:
        raise SystemExit(f"unknown command {cmd}\n{__doc__}")


if __name__ == "__main__":
    main()
