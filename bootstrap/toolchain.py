"""Locate the build tools for the Meta Quest 3 pipeline.

Lookup order for every tool: environment variable -> runtime/ (downloaded by
bootstrap/fetch_runtime.py and bootstrap/fetch_vr_toolchain.py) -> PATH where it makes sense.

A machine that already has the tools elsewhere can list them in local_paths.json (git-ignored):

    {
      "FF7FS_JDK_BIN": "C:/path/to/jdk-21/bin",
      "FF7FS_BUILD_TOOLS": "C:/path/to/build-tools/36.0.0",
      "FF7FS_APKTOOL_JAR": "C:/path/to/apktool_3.0.3.jar",
      "FF7FS_NDK_ROOT": "C:/path/to/android-ndk-r27c",
      "FF7FS_OPENXR_DIR": "C:/path/to/openxr_loader_for_android-1.1.65 (extracted .aar)",
      "FF7FS_OODLE_DLL": "C:/path/to/oodle-data-shared.dll",
      "FF7FS_LUAC_DIR": "C:/path/to/folder/with/luac53.exe",
      "FF7FS_ADB": "C:/path/to/adb.exe",
      "FF7FS_QUEST_KEYSTORE": "C:/path/to/existing.jks",
      "FF7FS_QUEST_KEY_ALIAS": "alias",
      "FF7FS_QUEST_KEY_PASS": "password"
    }

The FF7FS_QUEST_KEYSTORE* entries are only needed to keep updating a game that is already installed
with another signature; otherwise build_quest.py generates build/keystore/quest-local.jks.
"""
from __future__ import annotations

import json
import os
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RUNTIME = ROOT / "runtime"
LOCAL_PATHS = ROOT / "local_paths.json"


def apply_local_paths() -> None:
    """Export local_paths.json entries as environment variables (existing variables win)."""
    if LOCAL_PATHS.is_file():
        for key, value in json.loads(LOCAL_PATHS.read_text(encoding="utf-8")).items():
            os.environ.setdefault(key, str(value))
    luac_dir = os.environ.get("FF7FS_LUAC_DIR")
    if luac_dir and luac_dir not in os.environ.get("PATH", ""):
        os.environ["PATH"] = luac_dir + os.pathsep + os.environ.get("PATH", "")
    oodle = RUNTIME / "tools" / "oodle-data-shared.dll"
    if "FF7FS_OODLE_DLL" not in os.environ and oodle.is_file():
        os.environ["FF7FS_OODLE_DLL"] = str(oodle)


def _env_path(name: str) -> Path | None:
    value = os.environ.get(name)
    return Path(value) if value else None


def jdk_bin() -> Path:
    env = _env_path("FF7FS_JDK_BIN")
    if env and (env / "java").is_file():
        return env
    if (RUNTIME / "jdk21").is_dir():
        java = next((RUNTIME / "jdk21").rglob("bin/java.exe"), None)
        if java:
            return java.parent
    found = shutil.which("java")
    if found:
        return Path(found).parent
    raise FileNotFoundError("JDK 21 not found. Run `python bootstrap/fetch_runtime.py --skip-sdk` or set FF7FS_JDK_BIN.")


_ZIPALIGN = "zipalign.exe" if os.name == "nt" else "zipalign"


def build_tools() -> Path:
    env = _env_path("FF7FS_BUILD_TOOLS")
    if env and (env / _ZIPALIGN).is_file():
        return env
    root = RUNTIME / "sdk" / "build-tools"
    if root.is_dir():
        for version in sorted((d for d in root.iterdir() if d.is_dir()), reverse=True):
            if (version / _ZIPALIGN).is_file() and (version / "lib" / "apksigner.jar").is_file():
                return version
    sys_bt = Path.home() / "android-sdk" / "build-tools"
    if sys_bt.is_dir():
        for v in sorted((d for d in sys_bt.iterdir() if d.is_dir()), reverse=True):
            if (v / _ZIPALIGN).is_file() and (v / "lib" / "apksigner.jar").is_file():
                return v
    raise FileNotFoundError("Android build-tools not found. Set FF7FS_BUILD_TOOLS.")


def apktool_jar() -> Path:
    env = _env_path("FF7FS_APKTOOL_JAR")
    if env and env.is_file():
        return env
    jar = RUNTIME / "tools" / "apktool.jar"
    if jar.is_file():
        return jar
    for cand in (Path("/usr/share/apktool/apktool.jar"), Path("/usr/local/bin/apktool.jar")):
        if cand.is_file():
            return cand
    raise FileNotFoundError("apktool.jar not found. Set FF7FS_APKTOOL_JAR.")


def _ndk_prebuilt_dir() -> str:
    """Host-specific NDK prebuilt directory name."""
    if sys.platform == "win32":
        return "windows-x86_64"
    if sys.platform == "darwin":
        return "darwin-x86_64"
    return "linux-x86_64"


def ndk_tool_bin(ndk: Path, tool: str) -> Path:
    """Path to an NDK prebuilt tool, resolving the host wrapper suffix.

    On Windows the NDK only ships target tools as .cmd wrapper scripts,
    which must be invoked via cmd /c.
    """
    tool_path = (
        ndk / "toolchains" / "llvm" / "prebuilt" / _ndk_prebuilt_dir() / "bin" / tool
    )
    if os.name == "nt":
        for suffix in (".cmd", ".exe", ""):
            cand = Path(str(tool_path) + suffix)
            if cand.is_file():
                return cand
    return tool_path


def ndk_tool_cmd(ndk: Path, tool: str) -> list[str]:
    """Command list to invoke an NDK tool, prefixing cmd /c on Windows for .cmd wrappers."""
    tool_path = ndk_tool_bin(ndk, tool)
    if os.name == "nt" and str(tool_path).endswith(".cmd"):
        return ["cmd", "/c", str(tool_path)]
    return [str(tool_path)]


def ndk_clang_bin(ndk: Path) -> Path:
    """Path to aarch64-linux-android29-clang."""
    return ndk_tool_bin(ndk, "aarch64-linux-android29-clang")


def ndk_clang_cmd(ndk: Path) -> list[str]:
    """Command list to invoke aarch64-linux-android29-clang."""
    return ndk_tool_cmd(ndk, "aarch64-linux-android29-clang")


def ndk_clangxx_bin(ndk: Path) -> Path:
    """Path to aarch64-linux-android29-clang++."""
    return ndk_tool_bin(ndk, "aarch64-linux-android29-clang++")


def ndk_clangxx_cmd(ndk: Path) -> list[str]:
    """Command list to invoke aarch64-linux-android29-clang++."""
    return ndk_tool_cmd(ndk, "aarch64-linux-android29-clang++")


def ndk_root() -> Path:
    env = _env_path("FF7FS_NDK_ROOT")
    for cand in (env, RUNTIME / "ndk"):
        if cand and (cand / "toolchains" / "llvm" / "prebuilt" / _ndk_prebuilt_dir() / "bin").is_dir():
            return cand
    sys_ndk = Path.home() / "android-sdk" / "ndk"
    if sys_ndk.is_dir():
        for v in sorted((d for d in sys_ndk.iterdir() if d.is_dir()), reverse=True):
            if (v / "toolchains" / "llvm" / "prebuilt" / _ndk_prebuilt_dir() / "bin").is_dir():
                return v
    raise FileNotFoundError("Android NDK not found. Set FF7FS_NDK_ROOT.")


def openxr_dir() -> Path:
    """Extracted openxr_loader_for_android .aar (prefab headers + jni/arm64-v8a/libopenxr_loader.so)."""
    env = _env_path("FF7FS_OPENXR_DIR")
    for cand in (env, RUNTIME / "openxr"):
        if cand and (cand / "jni" / "arm64-v8a" / "libopenxr_loader.so").is_file():
            return cand
    raise FileNotFoundError("OpenXR loader not found. Run `python bootstrap/fetch_vr_toolchain.py` or set FF7FS_OPENXR_DIR.")


def openxr_include(oxr: Path) -> Path:
    return oxr / "prefab" / "modules" / "headers" / "include"


def adb() -> str:
    env = _env_path("FF7FS_ADB")
    if env and env.is_file():
        return str(env)
    # SideQuest ships its own adb; reusing it avoids restarting the adb server SideQuest is using.
    sidequest = Path(os.environ.get("LOCALAPPDATA", "")) / "Programs" / "SideQuest" / "resources" / "platform-tools" / "adb"
    for cand in (sidequest, RUNTIME / "sdk" / "platform-tools" / "adb"):
        if cand.is_file():
            return str(cand)
    found = shutil.which("adb")
    if found:
        return found
    raise FileNotFoundError("adb not found. Install SideQuest, run `python bootstrap/fetch_runtime.py` or set FF7FS_ADB.")


def python_exe() -> str:
    py = RUNTIME / "python" / "python.exe"
    return str(py) if py.is_file() else os.environ.get("FF7FS_PYTHON", "") or shutil.which("python") or "python"
