#!/usr/bin/env python3
"""Offline 127.0.0.1 loopback integration test for ff7fs_server.py.

Uses cached pure-Python wheels/tarballs from runtime/python-android/downloads/
if aiohttp or msgpack are not installed in the host interpreter, requiring zero
network access.
"""
from __future__ import annotations

import glob
import json
import os
import socket
import subprocess
import sys
import tarfile
import tempfile
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRV_SCRIPT = ROOT / "server" / "ff7fs_server.py"
DOWNLOADS_DIR = ROOT / "runtime" / "python-android" / "downloads"


def _pick_free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


def _prepare_offline_pythonpath(tmp_dir: Path) -> str:
    entries: list[str] = []
    pkg_dir = tmp_dir / "pkgs"
    pkg_dir.mkdir(parents=True, exist_ok=True)
    msgpack_tgz = DOWNLOADS_DIR / "msgpack-1.2.4.tar.gz"
    if msgpack_tgz.is_file():
        with tarfile.open(msgpack_tgz, "r:gz") as tf:
            for member in tf.getmembers():
                if member.name.startswith("msgpack-1.2.4/msgpack/") and member.name.endswith(".py"):
                    member.name = member.name.removeprefix("msgpack-1.2.4/")
                    tf.extract(member, pkg_dir)
        entries.append(str(pkg_dir))
    entries.extend(sorted(glob.glob(str(DOWNLOADS_DIR / "*.whl"))))
    existing = os.environ.get("PYTHONPATH", "")
    if existing:
        entries.append(existing)
    return os.pathsep.join(entries)


def _post_json(base: str, path: str, payload: dict, account: str = "test-account-1") -> dict:
    req = urllib.request.Request(
        f"{base}{path}",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json", "X-FF7FS-Account": account},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=2.0) as resp:
        return json.loads(resp.read().decode("utf-8"))


def run_offline_suite() -> int:
    port = _pick_free_port()
    with tempfile.TemporaryDirectory(prefix="ff7fs_offline_suite_") as tmp:
        tmp_path = Path(tmp)
        userdata_dir = tmp_path / "userdata"
        userdata_dir.mkdir(parents=True, exist_ok=True)

        env = os.environ.copy()
        env["PYTHONPATH"] = _prepare_offline_pythonpath(tmp_path)
        env["FF7FS_USERDATA"] = str(userdata_dir)

        proc = subprocess.Popen(
            list((sys.executable, str(SRV_SCRIPT), "--host", "127.0.0.1", "--http-port", str(port), "--https-port", "0")),
            cwd=str(ROOT),
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
        )
        try:
            base = f"http://127.0.0.1:{port}"
            info: dict | None = None
            for _ in range(40):
                try:
                    with urllib.request.urlopen(f"{base}/ff7fs/server", timeout=0.5) as r:
                        info = json.loads(r.read().decode("utf-8"))
                        break
                except Exception:
                    time.sleep(0.15)
            if info is None:
                out_log = proc.stdout.read() if proc.stdout else ""
                raise RuntimeError(f"Offline test server failed to start on 127.0.0.1:{port}\n{out_log}")

            assert isinstance(info.get("server_id"), str) and info["server_id"], f"Invalid server_id: {info}"
            match_cfg = info.get("match_settings", {})
            assert match_cfg.get("bot_level") in {"original", "easy", "normal", "hard"}, f"Bad bot_level: {match_cfg}"
            assert isinstance(match_cfg.get("bot_cap"), int), f"Bad bot_cap: {match_cfg}"

            put_res = _post_json(
                base,
                "/ff7fs/crosshairs/put",
                {"mode": "controller", "active": 0, "profiles": list(({"color": "#00FFCC", "size": 12},))},
            )
            assert put_res.get("ok") is True, f"crosshairs/put failed: {put_res}"

            get_res = _post_json(base, "/ff7fs/crosshairs/get", {})
            profiles = get_res.get("crosshairs", {}).get("profiles", list())
            assert profiles and profiles[0].get("color") == "#00FFCC", f"crosshairs/get mismatch: {get_res}"

            bg_req = urllib.request.Request(
                f"{base}/lobby/ff7fs/home_background",
                data=b"{}",
                headers={"Content-Type": "application/json", "X-FF7FS-Account": "test-account-1"},
                method="POST",
            )
            with urllib.request.urlopen(bg_req, timeout=2.0) as bg_resp:
                assert bg_resp.status == 200, f"home_background HTTP status: {bg_resp.status}"

            hit_ok = _post_json(
                base,
                "/mp/combat/validate",
                {
                    "muzzle": list((100, 0, 0)),
                    "origin": list((0, 0, 0)),
                    "aim_dir": list((1, 0, 0)),
                    "impact": list((1000, 10, 0)),
                },
            )
            hit_bad = _post_json(
                base,
                "/mp/combat/validate",
                {
                    "muzzle": list((900, 0, 0)),
                    "origin": list((0, 0, 0)),
                    "aim_dir": list((1, 0, 0)),
                    "impact": list((1000, 10, 0)),
                },
            )
            assert hit_ok.get("ok") is True, f"Expected valid hit: {hit_ok}"
            assert hit_bad.get("ok") is False, f"Expected rejected hit: {hit_bad}"

            print("PASS: Offline 127.0.0.1 integration suite verified:")
            print(f"  server_id       : {info['server_id']} (mode={info.get('mode')})")
            print(f"  match_settings  : {match_cfg}")
            print(f"  crosshairs_rev  : {get_res['crosshairs'].get('rev')}")
            print(f"  combat_validate : ok={hit_ok['ok']}, rejected_reason={hit_bad.get('reason')}")
            return 0
        finally:
            proc.terminate()
            proc.wait(timeout=5)


if __name__ == "__main__":
    raise SystemExit(run_offline_suite())
