#!/usr/bin/env python3
"""Build libooz.so: the open-source Oodle decompressor for reading the game paks on the Quest.

The game's paks are compressed with Oodle (Kraken), whose library exists only for the PC. ooz
(Powzix, GPL-3.0-or-later) decompresses the same formats; on the 1.0.28 paks it is byte-identical
to the official Oodle library (all 69,170 Oodle blocks of the main pak, checked on 2026-12-05).

  1. Downloads kraken.cpp, lzna.cpp, bitknit.cpp at a pinned commit and SIMDe's amalgamated
     x86/sse2.h (MIT), all checked against the SHA-256 in bootstrap/runtime_manifest.json, into
     runtime/ooz/.
  2. Points them at quest_prep/ooz_compat.h instead of the MSVC stdafx.h and replaces ooz's
     command-line tool with one exported C function:
         int ooz_decompress(const uint8_t *src, size_t src_len, uint8_t *dst, size_t dst_len);
     It returns dst_len on success and may write up to 64 bytes past dst + dst_len.
  3. Compiles build/prep/libooz.so with the NDK (arm64, libc++ linked statically).

mods/paks/pak_v9.py loads it when there is no Oodle DLL (FF7FS_OOZ_LIB or libooz.so).

    python quest_prep/build_ooz.py
"""
from __future__ import annotations

import shutil
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from bootstrap import toolchain  # noqa: E402
from quest_prep.prep_tools import fetch, manifest  # noqa: E402

COMPAT = ROOT / "quest_prep" / "ooz_compat.h"
OUT = ROOT / "build" / "prep" / "libooz.so"
CLI_MARKER = "// The decompressor will write outside of the target buffer."
EXPORT = '''
extern "C" __attribute__((visibility("default")))
int ooz_decompress(const uint8_t *src, size_t src_len, uint8_t *dst, size_t dst_len) {
  return Kraken_Decompress(src, src_len, dst, dst_len);
}
'''


def _manifest() -> dict:
    return manifest("ooz")


def _fetch(url: str, sha256: str, dest: Path) -> bytes:
    return fetch(url, sha256, dest, tag="build_ooz")


def sources() -> dict[str, bytes]:
    """{relative path: content} of the adapted ooz sources, ooz_compat.h and x86/sse2.h."""
    cfg = _manifest()
    rt = toolchain.RUNTIME / cfg["dest"]
    out: dict[str, bytes] = {"ooz_compat.h": COMPAT.read_bytes()}
    for f in cfg["files"]:
        name = f["url"].rsplit("/", 1)[1]
        text = _fetch(f["url"], f["sha256"], rt / name).decode("latin-1")
        if text.count('#include "stdafx.h"') != 1:
            raise RuntimeError(f"{name}: expected one stdafx.h include")
        text = text.replace('#include "stdafx.h"', '#include "ooz_compat.h"')
        if name == "kraken.cpp":
            if text.count(CLI_MARKER) != 1:
                raise RuntimeError("kraken.cpp: command-line section marker not found")
            text = text[: text.index(CLI_MARKER)] + EXPORT
        out[name] = text.encode("latin-1")
    simde = cfg["simde"]
    archive = rt / simde["url"].rsplit("/", 1)[1]
    _fetch(simde["url"], simde["sha256"], archive)
    with tarfile.open(archive, "r:xz") as tf:
        out["x86/sse2.h"] = tf.extractfile(simde["member"]).read()
    return out


def build_ooz() -> Path:
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="ff7fs_ooz_build_") as tmp_str:
        tmp = Path(tmp_str)
        for rel, data in sources().items():
            (tmp / rel).parent.mkdir(parents=True, exist_ok=True)
            (tmp / rel).write_bytes(data)
        out_tmp = tmp / OUT.name
        subprocess.run([
            "g++", "-std=c++14", "-O2", "-w", "-fPIC", "-shared",
            "-fvisibility=hidden", f"-I{tmp}", *(str(tmp / n) for n in ("kraken.cpp", "lzna.cpp", "bitknit.cpp")),
            "-Wl,-soname,libooz.so", "-Wl,--no-undefined", "-o", str(out_tmp),
        ], check=True)
        shutil.copy2(out_tmp, OUT)
    print(f"[build_ooz] {OUT.relative_to(ROOT)} ({OUT.stat().st_size:,} B)", flush=True)
    return OUT


if __name__ == "__main__":
    build_ooz()


def build_ooz_android() -> Path:
    out_arm64 = ROOT / "build" / "prep" / "libooz_arm64.so"
    out_arm64.parent.mkdir(parents=True, exist_ok=True)
    clangxx = toolchain.ndk_root() / "toolchains" / "llvm" / "prebuilt" / "linux-x86_64" / "bin" / "aarch64-linux-android29-clang++"
    with tempfile.TemporaryDirectory(prefix="ff7fs_ooz_arm64_") as tmp_str:
        tmp = Path(tmp_str)
        for rel, data in sources().items():
            (tmp / rel).parent.mkdir(parents=True, exist_ok=True)
            (tmp / rel).write_bytes(data)
        out_tmp = tmp / "libooz.so"
        subprocess.run([
            str(clangxx), "-std=c++14", "-O2", "-w", "-fPIC", "-shared", "-static-libstdc++",
            "-fvisibility=hidden", f"-I{tmp}", *(str(tmp / n) for n in ("kraken.cpp", "lzna.cpp", "bitknit.cpp")),
            "-Wl,-soname,libooz.so", "-Wl,--no-undefined", "-o", str(out_tmp),
        ], check=True)
        shutil.copy2(out_tmp, out_arm64)
    print(f"[build_ooz] {out_arm64.relative_to(ROOT)} ({out_arm64.stat().st_size:,} B)", flush=True)
    return out_arm64
