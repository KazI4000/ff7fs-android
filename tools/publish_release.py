#!/usr/bin/env python3
"""Build ff7fs-android-setup.apk and publish a GitHub Release with the APK attached."""
import json
import os
import re
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REPO = "KazI4000/ff7fs-android"
MANIFEST = ROOT / "quest_prep" / "app" / "AndroidManifest.xml"
CHANGELOG = ROOT / "CHANGELOG.md"
APK_PATH = ROOT / "build" / "prep" / "ff7fs-android-setup.apk"


def detect_version() -> tuple[str, str]:
    txt = MANIFEST.read_text(encoding="utf-8")
    m_name = re.search(r'android:versionName="([^"]+)"', txt)
    m_code = re.search(r'android:versionCode="([^"]+)"', txt)
    if not m_name or not m_code:
        raise RuntimeError("Could not parse versionName/versionCode from AndroidManifest.xml")
    return m_name.group(1), m_code.group(1)


def extract_notes(ver: str) -> str:
    txt = CHANGELOG.read_text(encoding="utf-8")
    pat = re.compile(rf"^## \[.*?v{re.escape(ver)}\].*?\n(.*?)(?=^## \[|\Z)", re.M | re.S)
    m = pat.search(txt)
    return m.group(1).strip() if m else f"Release v{ver}"


def get_github_token() -> str:
    tok = (os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN") or "").strip()
    if tok:
        return tok
    try:
        out = subprocess.check_output(
            ["git", "credential", "fill"],
            input="protocol=https\nhost=github.com\n\n",
            text=True,
            stderr=subprocess.DEVNULL,
        )
        for line in out.splitlines():
            if line.startswith("password="):
                return line.split("=", 1)[1].strip()
    except Exception:
        pass
    raise RuntimeError("No GitHub token found. Export GITHUB_TOKEN=<pat> and re-run.")


def api_json(method: str, url: str, token: str, payload: dict | None = None) -> dict:
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    req = urllib.request.Request(
        url,
        data=data,
        method=method,
        headers={
            "Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github+json",
            "Content-Type": "application/json",
            "User-Agent": "ff7fs-release-publisher",
        },
    )
    with urllib.request.urlopen(req) as resp:
        return json.loads(resp.read().decode("utf-8"))


def main() -> int:
    ver, code = detect_version()
    tag = sys.argv[1] if len(sys.argv) > 1 else f"v{ver}"
    notes = extract_notes(ver)
    token = get_github_token()

    if not APK_PATH.is_file():
        subprocess.check_call([sys.executable, str(ROOT / "quest_prep" / "build_prep_app.py")], cwd=ROOT)

    print(f"[publish_release] Publishing {REPO} {tag} (versionCode={code})...")
    try:
        rel = api_json("GET", f"https://api.github.com/repos/{REPO}/releases/tags/{tag}", token)
        rel = api_json(
            "PATCH",
            f"https://api.github.com/repos/{REPO}/releases/{rel['id']}",
            token,
            {"name": f"FF7FS Android Setup {tag}", "body": notes, "draft": False, "prerelease": False},
        )
    except urllib.error.HTTPError as e:
        if e.code != 404:
            raise
        rel = api_json(
            "POST",
            f"https://api.github.com/repos/{REPO}/releases",
            token,
            {
                "tag_name": tag,
                "target_commitish": "main",
                "name": f"FF7FS Android Setup {tag}",
                "body": notes,
                "draft": False,
                "prerelease": False,
            },
        )

    for asset in rel.get("assets", []):
        if asset.get("name") == APK_PATH.name:
            req = urllib.request.Request(
                f"https://api.github.com/repos/{REPO}/releases/assets/{asset['id']}",
                method="DELETE",
                headers={
                    "Authorization": f"Bearer {token}",
                    "Accept": "application/vnd.github+json",
                    "User-Agent": "ff7fs-release-publisher",
                },
            )
            urllib.request.urlopen(req).read()

    upload_url = rel["upload_url"].split("{", 1)[0] + f"?name={APK_PATH.name}"
    apk_bytes = APK_PATH.read_bytes()
    req = urllib.request.Request(
        upload_url,
        data=apk_bytes,
        method="POST",
        headers={
            "Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github+json",
            "Content-Type": "application/vnd.android.package-archive",
            "Content-Length": str(len(apk_bytes)),
            "User-Agent": "ff7fs-release-publisher",
        },
    )
    uploaded = json.loads(urllib.request.urlopen(req).read().decode("utf-8"))
    print(f"[publish_release] Done! Release URL: {rel['html_url']}")
    print(f"[publish_release] Asset URL:   {uploaded['browser_download_url']} ({len(apk_bytes):,} B)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
