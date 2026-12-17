#!/usr/bin/env python3
"""Build the Quest prep app (io.github.kazi4000.ff7fsandroid) on the PC, without Gradle.

  1. aapt2 link: quest_prep/app/AndroidManifest.xml against android.jar (platform 34)
  2. javac + d8: quest_prep/java/ (DexTool) and quest_prep/app/java/ with apksig and smali
  3. native libraries (lib/arm64-v8a/, stored):
       the app's own   libff7fs_prep.so (quest_prep/app/jni/ff7fs_prep.c: CPython <-> Java),
                       libooz.so (quest_prep/build_ooz.py), CPython's libpython3.14.so and
                       lib{crypto,ssl,sqlite3}_python.so (quest_host/python_runtime.py)
       for the game    libff7fs_host.so (quest_host/), libff7fs_openxr.so and the OpenXR
                       loader (native_vr/), copied into the game's config split on the headset
  4. assets/prep/python_base.tar (CPython's standard library + the game's server: the app's own
     Python and the base of the game's python.tar) and assets/prep/repo.tar (the build scripts
     of this repository that run on the headset: quest_prep/prep_pipeline.py and what it uses)
  5. aligned (apk_zip.py) and signed with the app's own key, build/keystore/ff7fsandroid-app.p12

Nothing of the game is in the app: it builds the game from the user's zip on the headset.

Optional branding, kept outside the repository (environment or local_paths.json):
  FF7FS_PREP_ICON    square image -> the launcher icon (else one drawn here: launcher_icon_png)
  FF7FS_PREP_BANNER  wide image   -> the setup screen's header (assets/prep/banner.jpg)

The app key is the app's identity on SideQuest: SideQuest and Android only accept updates signed
with it. It is generated once, never committed; back it up (keys.txt records where it is).

    python quest_prep/build_prep_app.py     ->  build/prep/ff7fs-android-setup.apk
"""
from __future__ import annotations

import io
import os
import re
import shutil
import struct
import subprocess
import sys
import tarfile
import tempfile
import zipfile
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from bootstrap import toolchain  # noqa: E402
from quest_prep.apk_zip import check_alignment, rewrite_apk  # noqa: E402
from quest_prep.prep_tools import fetch, manifest, smali_jars  # noqa: E402

APP_DIR = ROOT / "quest_prep" / "app"
JNI_SRC = APP_DIR / "jni" / "ff7fs_prep.c"
# Repository files the headset runs (quest_prep/prep_pipeline.py and its imports), by top folder.
REPO_DIRS = ("bootstrap", "mods", "patches", "quest_host", "quest_prep", "server", "tools")
REPO_FILES = ("settings.ini",)
REPO_SKIP_SUFFIXES = (".c", ".h", ".java", ".xml", ".pyc", ".md")
JAVA_DIRS = (ROOT / "quest_prep" / "java", APP_DIR / "java")
OUT = ROOT / "build" / "prep" / "ff7fs-android-setup.apk"
APP_KEYSTORE = ROOT / "build" / "keystore" / "ff7fsandroid-app.p12"
APP_KEY_ALIAS = "ff7fsandroid"
MIN_SDK, TARGET_SDK = 29, 32


def android_jar() -> Path:
    cfg = manifest("android_platform")
    dest = toolchain.RUNTIME / cfg["dest"] / "android.jar"
    if not dest.is_file():
        archive = fetch(cfg["url"], cfg["sha256"], toolchain.RUNTIME / "downloads" / cfg["url"].rsplit("/", 1)[1])
        import io
        with zipfile.ZipFile(io.BytesIO(archive)) as z:
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(z.read(cfg["member"]))
    return dest


def apksig_jar() -> Path:
    cfg = manifest("apksig")
    dest = toolchain.RUNTIME / cfg["dest"] / cfg["url"].rsplit("/", 1)[1]
    fetch(cfg["url"], cfg["sha256"], dest)
    return dest


def app_keystore(jdk: Path) -> tuple[Path, str]:
    if not APP_KEYSTORE.is_file():
        APP_KEYSTORE.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(prefix="ff7fs_ks_") as tmp:  # keytool dislikes non-ASCII paths
            ks = Path(tmp) / APP_KEYSTORE.name
            subprocess.run([str(jdk / "keytool"), "-genkeypair", "-keystore", str(ks), "-storetype", "PKCS12",
                            "-alias", APP_KEY_ALIAS, "-keyalg", "RSA", "-keysize", "4096", "-validity", "15000",
                            "-storepass", "android", "-keypass", "android",
                            "-dname", "CN=KazI4000 FF7FS Android Setup, O=KazI4000, C=US"],
                           check=True, stdout=subprocess.DEVNULL)
            shutil.copy2(ks, APP_KEYSTORE)
        print(f"[build_prep_app] Generated the app signing key {APP_KEYSTORE.relative_to(ROOT)}: BACK IT UP", flush=True)
    return APP_KEYSTORE, "android"


def launcher_icon_png(size: int = 192, ss: int = 4) -> bytes:
    """The app icon, drawn here (no image in the repository): a Mako-green diamond emblem on a dark
    rounded square, as on the setup screen (Style.java). Supersampled ss x ss for smooth edges."""
    bg, edge, accent = (21, 26, 34), (16, 92, 76), (24, 232, 178)
    n = size * ss
    c = n / 2.0
    radius, border = 0.22 * n, 0.025 * n
    outer, ring, core = 0.34 * n, 0.27 * n, 0.15 * n

    def in_square(x: float, y: float, inset: float) -> bool:
        lo, hi = inset, n - inset
        r = max(radius - inset, 0.0)
        qx = min(max(x, lo + r), hi - r)
        qy = min(max(y, lo + r), hi - r)
        return lo <= x <= hi and lo <= y <= hi and (x - qx) ** 2 + (y - qy) ** 2 <= r * r

    def in_diamond(x: float, y: float, r: float) -> bool:
        return abs(x - c) / (r * 0.92) + abs(y - c) / r <= 1.0

    rows = []
    for py in range(size):
        row = bytearray([0])  # PNG filter type 0
        for px in range(size):
            r = g = b = hits = 0
            for sy in range(ss):
                y = py * ss + sy + 0.5
                for sx in range(ss):
                    x = px * ss + sx + 0.5
                    if not in_square(x, y, 0):
                        continue
                    if in_diamond(x, y, core) or (in_diamond(x, y, outer) and not in_diamond(x, y, ring)):
                        col = accent
                    elif not in_square(x, y, border):
                        col = edge
                    else:
                        col = bg
                    r += col[0]
                    g += col[1]
                    b += col[2]
                    hits += 1
            if hits:
                row += bytes([r // hits, g // hits, b // hits, 255 * hits // (ss * ss)])
            else:
                row += bytes(4)
        rows.append(bytes(row))

    def chunk(kind: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)

    header = struct.pack(">IIBBBBB", size, size, 8, 6, 0, 0, 0)  # 8-bit RGBA, straight alpha
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header) + chunk(b"IDAT", zlib.compress(b"".join(rows), 9))
            + chunk(b"IEND", b""))


def branding() -> tuple[bytes, bytes]:
    import os, shutil, subprocess, tempfile
    icon_env = os.environ.get("FF7FS_PREP_ICON", "")
    banner_env = os.environ.get("FF7FS_PREP_BANNER", "")
    icon_src = Path(icon_env) if icon_env and Path(icon_env).is_file() else (ROOT / "docs" / "images" / "icon.png")
    banner_src = Path(banner_env) if banner_env and Path(banner_env).is_file() else (ROOT / "docs" / "images" / "logo.png")

    def _convert_png(src_path: Path, w: int, h: int, pad: bool = False) -> bytes | None:
        if not src_path.is_file():
            return None
        try:
            from PIL import Image
            import io
            im = Image.open(src_path).convert("RGBA")
            if pad:
                im.thumbnail((w, h), Image.Resampling.LANCZOS)
                canvas = Image.new("RGBA", (w, h), (18, 28, 42, 255))
                canvas.paste(im, ((w - im.width) // 2, (h - im.height) // 2), im)
                im = canvas
            else:
                im = im.resize((w, h), Image.Resampling.LANCZOS)
            buf = io.BytesIO()
            im.save(buf, "PNG")
            return buf.getvalue()
        except Exception:
            pass
        with tempfile.TemporaryDirectory(prefix="ff7fs_brand_") as tmp:
            out = Path(tmp) / "out.png"
            for tool in ("magick", "convert"):
                if shutil.which(tool):
                    if pad:
                        cmd = [tool, str(src_path), "-resize", f"{w}x{h}", "-background", "rgb(18,28,42)",
                               "-gravity", "center", "-extent", f"{w}x{h}", f"PNG32:{out}"]
                    else:
                        cmd = [tool, str(src_path), "-resize", f"{w}x{h}!", f"PNG32:{out}"]
                    if subprocess.run(cmd, capture_output=True).returncode == 0 and out.is_file():
                        return out.read_bytes()
            if shutil.which("ffmpeg"):
                vf = (f"scale={w}:{h}:force_original_aspect_ratio=decrease:flags=lanczos,"
                      f"pad={w}:{h}:(ow-iw)/2:(oh-ih)/2:color=0x121C2A" if pad else f"scale={w}:{h}:flags=lanczos")
                cmd = ["ffmpeg", "-y", "-loglevel", "error", "-i", str(src_path), "-vf", vf, "-frames:v", "1", str(out)]
                if subprocess.run(cmd, capture_output=True).returncode == 0 and out.is_file():
                    return out.read_bytes()
        return None

    icon_bytes = _convert_png(icon_src, 512, 512, pad=False)
    banner_bytes = _convert_png(banner_src, 1280, 420, pad=True)
    if icon_bytes and banner_bytes:
        return icon_bytes, banner_bytes

    import struct, zlib
    def _png(w: int, h: int) -> bytes:
        raw = (b"\x00" + bytes((18, 28, 42, 255)) * w) * h
        ch = lambda t, d: struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)
        return b"\x89PNG\r\n\x1a\n" + ch(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0)) + ch(b"IDAT", zlib.compress(raw)) + ch(b"IEND", b"")
    return icon_bytes or _png(512, 512), banner_bytes or _png(1280, 420)

def _tar(members: dict[str, bytes]) -> bytes:
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w", format=tarfile.USTAR_FORMAT) as tf:
        for name in sorted(members):  # deterministic
            ti = tarfile.TarInfo(name)
            ti.size = len(members[name])
            ti.mode = 0o644
            ti.mtime = 0
            tf.addfile(ti, io.BytesIO(members[name]))
    return buf.getvalue()


def repo_members() -> dict[str, bytes]:
    """The repository's files under REPO_DIRS (tracked or new, never ignored ones such as build/)."""
    listed = subprocess.run(["git", "ls-files", "--cached", "--others", "--exclude-standard", "-z", *REPO_DIRS,
                             *REPO_FILES], cwd=ROOT, check=True, capture_output=True).stdout.decode("utf-8")
    members = {}
    for rel in filter(None, listed.split("\0")):
        path = ROOT / rel
        if path.is_file() and not rel.endswith(REPO_SKIP_SUFFIXES) and "/app/" not in rel and "/java/" not in rel:
            members[rel] = path.read_bytes()
    required = {"bootstrap/build_quest.py", "bootstrap/build_android.py", "quest_prep/prep_pipeline.py"}
    missing = required - members.keys()
    if missing:
        raise RuntimeError(f"repo.tar missing required files: {sorted(missing)}")
    return members


def build_prep_lib(py_libs: dict[str, bytes]) -> bytes:
    """libff7fs_prep.so: NDK clang, CPython headers, linked to libpython3.14.so."""
    from quest_host.python_runtime import python_include_dir
    clang_cmd = toolchain.ndk_clang_cmd(toolchain.ndk_root())
    with tempfile.TemporaryDirectory(prefix="ff7fs_prep_jni_") as tmp_str:  # clang dislikes non-ASCII paths
        tmp = Path(tmp_str)
        shutil.copy2(JNI_SRC, tmp / JNI_SRC.name)
        shutil.copytree(python_include_dir(), tmp / "include")
        (tmp / "libpython3.14.so").write_bytes(py_libs["libpython3.14.so"])
        out = tmp / "libff7fs_prep.so"
        subprocess.run([*clang_cmd, "-std=c11", "-O2", "-Wall", "-Wextra", "-Werror", "-fPIC", "-shared",
                        f"-I{tmp / 'include'}", str(tmp / JNI_SRC.name), f"-L{tmp}", "-lpython3.14", "-llog",
                        "-Wl,-soname,libff7fs_prep.so", "-Wl,--no-undefined", "-o", str(out)], check=True)
        return out.read_bytes()


def native_libs() -> tuple[dict[str, bytes], bytes]:
    """({lib/arm64-v8a/name: bytes}, python_base.tar)."""
    from quest_host.build_host import build_host_lib
    from quest_host.python_runtime import python_base_members
    from quest_prep.build_ooz import build_ooz_android
    members, py_libs = python_base_members()
    libs = {
        "libff7fs_prep.so": build_prep_lib(py_libs),
        "libooz.so": build_ooz_android().read_bytes(),
        **py_libs,
        "libff7fs_host.so": build_host_lib().read_bytes(),
    }
    return {f"lib/arm64-v8a/{n}": b for n, b in libs.items()}, _tar(members)


def build_prep_app() -> Path:
    jdk = toolchain.jdk_bin()
    bt = toolchain.build_tools()
    platform = android_jar()
    libs = smali_jars() + [apksig_jar()]
    stored, python_base = native_libs()
    assets = {"assets/prep/python_base.tar": python_base, "assets/prep/repo.tar": _tar(repo_members())}
    icon_png, banner = branding()
    if banner:
        assets["assets/prep/banner.jpg"] = banner
    keystore, password = app_keystore(jdk)
    sources = [s for d in JAVA_DIRS for s in sorted(d.rglob("*.java"))]
    # aapt2 and d8 dislike non-ASCII paths ("Área de Trabalho"): work in %TEMP%.
    with tempfile.TemporaryDirectory(prefix="ff7fs_prep_app_") as tmp_str:
        tmp = Path(tmp_str)
        jar = tmp / "android.jar"
        shutil.copy2(platform, jar)
        local_libs = []
        for lib in libs:
            shutil.copy2(lib, tmp / lib.name)
            local_libs.append(tmp / lib.name)
        m_txt = (APP_DIR / "AndroidManifest.xml").read_text(encoding="utf-8")
        try:
            desc = subprocess.check_output(["git", "describe", "--tags", "--long"], cwd=ROOT, text=True).strip()
            tag, ahead, _ = desc.rsplit("-", 2)
            parts = [int(x) for x in tag.lstrip("v").split(".")]
            if int(ahead) > 0:
                parts[-1] += 1
            ver_name = ".".join(str(x) for x in parts)
        except Exception:
            ver_name = "1.4.0"
        ver_name = os.environ.get("FF7FS_VERSION", ver_name).lstrip("v")
        vp = [int(x) for x in ver_name.split(".")]
        ver_code = vp[0] * 10000 + vp[1] * 100 + vp[2]
        m_txt = re.sub(r'android:versionCode="\d+"', f'android:versionCode="{ver_code}"', m_txt)
        m_txt = re.sub(r'android:versionName="[^"]+"', f'android:versionName="{ver_name}"', m_txt)
        (tmp / "AndroidManifest.xml").write_text(m_txt, encoding="utf-8")
        print(f"[build_prep_app] versionName={ver_name} versionCode={ver_code}")
        icon = tmp / "res" / "mipmap-xxxhdpi" / "ic_launcher.png"
        icon.parent.mkdir(parents=True)
        icon.write_bytes(icon_png)
        compiled = tmp / "compiled"
        compiled.mkdir()
        subprocess.run([str(bt / "aapt2"), "compile", "-o", str(compiled), str(icon)], check=True)
        linked = tmp / "linked.apk"
        subprocess.run([str(bt / "aapt2"), "link", "-o", str(linked), "-I", str(jar),
                        "--manifest", str(tmp / "AndroidManifest.xml"), *map(str, sorted(compiled.glob("*.flat"))),
                        "--min-sdk-version", str(MIN_SDK), "--target-sdk-version", str(TARGET_SDK)], check=True)
        classes = tmp / "classes"
        classes.mkdir()
        cp = os.pathsep.join(str(p) for p in [jar, *local_libs])
        subprocess.run([str(jdk / "javac"), "--release", "11", "-Xlint:all,-options,-deprecation", "-Werror",
                        "-cp", cp, "-d", str(classes), *map(str, sources)], check=True)
        dex_dir = tmp / "dex"
        dex_dir.mkdir()
        class_files = [str(p) for p in classes.rglob("*.class")]
        subprocess.run([str(jdk / "java"), "-Xmx2g", "-cp", str(ROOT / "runtime/r8-8.7.18.jar") if (ROOT / "runtime/r8-8.7.18.jar").is_file() else str(bt / "lib" / "d8.jar"), "com.android.tools.r8.D8",
                        "--release", "--min-api", str(MIN_SDK), "--lib", str(jar), "--output", str(dex_dir),
                        *class_files, *map(str, local_libs)], check=True)
        dexes = {p.name: p.read_bytes() for p in sorted(dex_dir.glob("classes*.dex"))}
        unsigned = tmp / "unsigned.apk"
        rewrite_apk(linked, unsigned, added_stored=stored, added_deflated={**dexes, **assets})
        bad = check_alignment(unsigned)
        if bad:
            raise RuntimeError(f"unaligned: {bad}")
        ks_tmp = tmp / "app.p12"
        shutil.copy2(keystore, ks_tmp)
        signed = tmp / "signed.apk"
        apksigner = bt / "lib" / "apksigner.jar"
        subprocess.run([str(jdk / "java"), "-jar", str(apksigner), "sign", "--ks", str(ks_tmp),
                        "--ks-key-alias", APP_KEY_ALIAS, "--ks-pass", f"pass:{password}", "--key-pass", f"pass:{password}",
                        "--min-sdk-version", str(MIN_SDK), "--out", str(signed), str(unsigned)], check=True)
        subprocess.run([str(jdk / "java"), "-jar", str(apksigner), "verify", str(signed)], check=True)
        OUT.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(signed, OUT)
    print(f"[build_prep_app] {OUT.relative_to(ROOT)} ({OUT.stat().st_size:,} B, {len(dexes)} dex)", flush=True)
    return OUT


if __name__ == "__main__":
    toolchain.apply_local_paths()
    build_prep_app()
