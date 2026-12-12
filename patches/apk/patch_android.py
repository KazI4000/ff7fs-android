#!/usr/bin/env python3
"""Flatscreen Android edits on an apktool-decoded FF7FS 1.0.28 base APK, applied after patch_base.py."""
from __future__ import annotations

import sys
from pathlib import Path


def patch_manifest(manifest_path: Path) -> None:
    text = manifest_path.read_text(encoding="utf-8")
    assert "<application " in text
    app_tag = text.split("<application ", 1)[1].split(">", 1)[0]
    extra = []
    if "android:debuggable=" not in app_tag:
        extra.append("android:debuggable=\"true\"")
    if "android:usesCleartextTraffic=" not in app_tag:
        extra.append("android:usesCleartextTraffic=\"true\"")
    if "android:isGame=" not in app_tag:
        extra.append("android:isGame=\"true\"")
    if "android:appCategory=" not in app_tag:
        extra.append("android:appCategory=\"game\"")
    if extra:
        text = text.replace("<application ", "<application " + " ".join(extra) + " ", 1)
    text = text.replace("android:debuggable=\"false\"", "android:debuggable=\"true\"")

    mic = "<uses-feature android:name=\"android.hardware.microphone\" android:required=\"true\"/>"
    assert mic in text, "Expected microphone uses-feature not found"
    text = text.replace(
        mic,
        "<uses-feature android:name=\"android.hardware.microphone\" android:required=\"false\"/>\n"
        "    <uses-feature android:name=\"android.hardware.gamepad\" android:required=\"false\"/>",
    )

    splash_filter = (
        "            <intent-filter>\n"
        "                <action android:name=\"android.intent.action.MAIN\"/>\n"
        "                <category android:name=\"android.intent.category.LAUNCHER\"/>\n"
        "            </intent-filter>\n"
    )
    assert splash_filter in text, "Expected SplashActivity MAIN/LAUNCHER intent-filter not found"
    text = text.replace(splash_filter, "", 1)
    anchor = "            <meta-data android:name=\"android.app.lib_name\" android:value=\"UE4\"/>\n"
    assert anchor in text, "Expected GameActivity lib_name meta-data not found"
    text = text.replace(
        anchor,
        anchor
        + "            <intent-filter>\n"
        "                <action android:name=\"android.intent.action.MAIN\"/>\n"
        "                <category android:name=\"android.intent.category.LAUNCHER\"/>\n"
        "            </intent-filter>\n",
        1,
    )
    manifest_path.write_text(text, encoding="utf-8")
    print("[patch_android] AndroidManifest.xml: debuggable, cleartext, GameActivity launcher", flush=True)


def patch_gameactivity(base_dir: Path) -> None:
    ga = base_dir / "smali_classes2" / "com" / "epicgames" / "ue4" / "GameActivity.smali"
    assert ga.is_file(), f"Missing {ga}"
    text = ga.read_text(encoding="utf-8")

    load_anchor = (
        "    const-string v0, \"c++_shared\"\n\n"
        "    invoke-static {v0}, Ljava/lang/System;->loadLibrary(Ljava/lang/String;)V\n"
    )
    assert load_anchor in text, "Expected loadLibrary c++_shared anchor not found in GameActivity.smali"
    text = text.replace(
        load_anchor,
        load_anchor + "\n"
        "    const-string v0, \"ff7fs_host\"\n\n"
        "    invoke-static {v0}, Ljava/lang/System;->loadLibrary(Ljava/lang/String;)V\n",
        1,
    )

    oncreate_anchor = "    sput-object v8, Lcom/epicgames/ue4/GameActivity;->a1:Lcom/epicgames/ue4/GameActivity;\n"
    assert oncreate_anchor in text, "Expected onCreate a1 anchor not found in GameActivity.smali"
    text = text.replace(
        oncreate_anchor,
        oncreate_anchor + "\n"
        "    invoke-static {v8}, Lcom/epicgames/ue4/GameActivity;->ff7fsHostOnCreate(Landroid/app/Activity;)V\n",
        1,
    )

    text += "\n.method public static native ff7fsHostOnCreate(Landroid/app/Activity;)V\n.end method\n"
    ga.write_text(text, encoding="utf-8")
    print("[patch_android] GameActivity.smali: ff7fs_host library + ff7fsHostOnCreate", flush=True)


def main() -> int:
    if len(sys.argv) != 2:
        print(__doc__)
        return 2
    base = Path(sys.argv[1])
    patch_manifest(base / "AndroidManifest.xml")
    patch_gameactivity(base)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
