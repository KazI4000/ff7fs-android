#!/usr/bin/env python3
"""Flatscreen Android edits on an apktool-decoded FF7FS 1.0.28 base APK, applied after patch_base.py."""
from __future__ import annotations

import sys
from pathlib import Path


JOIN_DIALOG_SMALI = '\n.class public Lcom/epicgames/ue4/Ff7fsJoinDialog;\n.super Ljava/lang/Object;\n.implements Ljava/lang/Runnable;\n.implements Landroid/content/DialogInterface$OnClickListener;\n\n.field private final activity:Landroid/app/Activity;\n.field private input:Landroid/widget/EditText;\n\n.method public constructor <init>(Landroid/app/Activity;)V\n    .locals 0\n    invoke-direct {p0}, Ljava/lang/Object;-><init>()V\n    iput-object p1, p0, Lcom/epicgames/ue4/Ff7fsJoinDialog;->activity:Landroid/app/Activity;\n    return-void\n.end method\n\n.method public static show(Landroid/app/Activity;)V\n    .locals 1\n    if-nez p0, :cond_0\n    return-void\n    :cond_0\n    new-instance v0, Lcom/epicgames/ue4/Ff7fsJoinDialog;\n    invoke-direct {v0, p0}, Lcom/epicgames/ue4/Ff7fsJoinDialog;-><init>(Landroid/app/Activity;)V\n    invoke-virtual {p0, v0}, Landroid/app/Activity;->runOnUiThread(Ljava/lang/Runnable;)V\n    return-void\n.end method\n\n.method private static readSavedUrl(Landroid/app/Activity;)Ljava/lang/String;\n    .locals 5\n    :try_start_0\n    new-instance v0, Ljava/io/File;\n    invoke-virtual {p0}, Landroid/app/Activity;->getFilesDir()Ljava/io/File;\n    move-result-object v1\n    new-instance v2, Ljava/io/File;\n    const-string v3, "ff7fs/join_url.txt"\n    invoke-direct {v2, v1, v3}, Ljava/io/File;-><init>(Ljava/io/File;Ljava/lang/String;)V\n    invoke-virtual {v2}, Ljava/io/File;->getPath()Ljava/lang/String;\n    move-result-object v1\n    invoke-direct {v0, v1}, Ljava/io/File;-><init>(Ljava/lang/String;)V\n    invoke-virtual {v0}, Ljava/io/File;->exists()Z\n    move-result v1\n    if-eqz v1, :cond_0\n    new-instance v1, Ljava/io/FileInputStream;\n    invoke-direct {v1, v0}, Ljava/io/FileInputStream;-><init>(Ljava/io/File;)V\n    const/16 v2, 0x200\n    new-array v2, v2, [B\n    invoke-virtual {v1, v2}, Ljava/io/FileInputStream;->read([B)I\n    move-result v3\n    invoke-virtual {v1}, Ljava/io/FileInputStream;->close()V\n    if-lez v3, :cond_0\n    new-instance v1, Ljava/lang/String;\n    const/4 v4, 0x0\n    invoke-direct {v1, v2, v4, v3}, Ljava/lang/String;-><init>([BII)V\n    invoke-virtual {v1}, Ljava/lang/String;->trim()Ljava/lang/String;\n    move-result-object v1\n    return-object v1\n    :cond_0\n    :try_end_0\n    .catch Ljava/lang/Throwable; {:try_start_0 .. :try_end_0} :catch_0\n    :catch_0\n    const-string v0, ""\n    return-object v0\n.end method\n' + '\n.method public run()V\n    .locals 4\n    new-instance v0, Landroid/widget/EditText;\n    iget-object v1, p0, Lcom/epicgames/ue4/Ff7fsJoinDialog;->activity:Landroid/app/Activity;\n    invoke-direct {v0, v1}, Landroid/widget/EditText;-><init>(Landroid/content/Context;)V\n    iput-object v0, p0, Lcom/epicgames/ue4/Ff7fsJoinDialog;->input:Landroid/widget/EditText;\n    const-string v1, "http://192.168.1.50:18080"\n    invoke-virtual {v0, v1}, Landroid/widget/EditText;->setHint(Ljava/lang/CharSequence;)V\n    const/4 v1, 0x1\n    invoke-virtual {v0, v1}, Landroid/widget/EditText;->setSingleLine(Z)V\n    iget-object v1, p0, Lcom/epicgames/ue4/Ff7fsJoinDialog;->activity:Landroid/app/Activity;\n    invoke-static {v1}, Lcom/epicgames/ue4/Ff7fsJoinDialog;->readSavedUrl(Landroid/app/Activity;)Ljava/lang/String;\n    move-result-object v1\n    invoke-virtual {v1}, Ljava/lang/String;->length()I\n    move-result v2\n    if-lez v2, :cond_0\n    invoke-virtual {v0, v1}, Landroid/widget/EditText;->setText(Ljava/lang/CharSequence;)V\n    invoke-virtual {v0, v2}, Landroid/widget/EditText;->setSelection(I)V\n    :cond_0\n    new-instance v1, Landroid/app/AlertDialog$Builder;\n    iget-object v2, p0, Lcom/epicgames/ue4/Ff7fsJoinDialog;->activity:Landroid/app/Activity;\n    invoke-direct {v1, v2}, Landroid/app/AlertDialog$Builder;-><init>(Landroid/content/Context;)V\n    const-string v2, "Join Multiplayer Host"\n    invoke-virtual {v1, v2}, Landroid/app/AlertDialog$Builder;->setTitle(Ljava/lang/CharSequence;)Landroid/app/AlertDialog$Builder;\n    const-string v2, "Enter Host IP or URL (LAN or Tailscale):"\n    invoke-virtual {v1, v2}, Landroid/app/AlertDialog$Builder;->setMessage(Ljava/lang/CharSequence;)Landroid/app/AlertDialog$Builder;\n    invoke-virtual {v1, v0}, Landroid/app/AlertDialog$Builder;->setView(Landroid/view/View;)Landroid/app/AlertDialog$Builder;\n    const-string v2, "Connect"\n    invoke-virtual {v1, v2, p0}, Landroid/app/AlertDialog$Builder;->setPositiveButton(Ljava/lang/CharSequence;Landroid/content/DialogInterface$OnClickListener;)Landroid/app/AlertDialog$Builder;\n    const-string v2, "Cancel"\n    const/4 v3, 0x0\n    invoke-virtual {v1, v2, v3}, Landroid/app/AlertDialog$Builder;->setNegativeButton(Ljava/lang/CharSequence;Landroid/content/DialogInterface$OnClickListener;)Landroid/app/AlertDialog$Builder;\n    invoke-virtual {v1}, Landroid/app/AlertDialog$Builder;->show()Landroid/app/AlertDialog;\n    return-void\n.end method\n' + '\n.method public onClick(Landroid/content/DialogInterface;I)V\n    .locals 4\n    const/4 v0, -0x1\n    if-eq p2, v0, :cond_0\n    return-void\n    :cond_0\n    iget-object v0, p0, Lcom/epicgames/ue4/Ff7fsJoinDialog;->input:Landroid/widget/EditText;\n    if-nez v0, :cond_1\n    return-void\n    :cond_1\n    invoke-virtual {v0}, Landroid/widget/EditText;->getText()Landroid/text/Editable;\n    move-result-object v0\n    invoke-virtual {v0}, Ljava/lang/Object;->toString()Ljava/lang/String;\n    move-result-object v0\n    invoke-virtual {v0}, Ljava/lang/String;->trim()Ljava/lang/String;\n    move-result-object v0\n    invoke-virtual {v0}, Ljava/lang/String;->length()I\n    move-result v1\n    if-nez v1, :cond_2\n    return-void\n    :cond_2\n    const-string v1, "http://"\n    invoke-virtual {v0, v1}, Ljava/lang/String;->startsWith(Ljava/lang/String;)Z\n    move-result v1\n    if-nez v1, :cond_3\n    const-string v1, "https://"\n    invoke-virtual {v0, v1}, Ljava/lang/String;->startsWith(Ljava/lang/String;)Z\n    move-result v1\n    if-nez v1, :cond_3\n    new-instance v1, Ljava/lang/StringBuilder;\n    invoke-direct {v1}, Ljava/lang/StringBuilder;-><init>()V\n    const-string v2, "http://"\n    invoke-virtual {v1, v2}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;\n    invoke-virtual {v1, v0}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;\n    invoke-virtual {v1}, Ljava/lang/StringBuilder;->toString()Ljava/lang/String;\n    move-result-object v0\n    :cond_3\n    const-string v1, ":"\n    const/16 v2, 0x8\n    invoke-virtual {v0, v1, v2}, Ljava/lang/String;->indexOf(Ljava/lang/String;I)I\n    move-result v1\n    if-gez v1, :cond_4\n    new-instance v1, Ljava/lang/StringBuilder;\n    invoke-direct {v1}, Ljava/lang/StringBuilder;-><init>()V\n    invoke-virtual {v1, v0}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;\n    const-string v2, ":18080"\n    invoke-virtual {v1, v2}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;\n    invoke-virtual {v1}, Ljava/lang/StringBuilder;->toString()Ljava/lang/String;\n    move-result-object v0\n    :cond_4\n    :try_start_0\n    new-instance v1, Ljava/io/File;\n    iget-object v2, p0, Lcom/epicgames/ue4/Ff7fsJoinDialog;->activity:Landroid/app/Activity;\n    invoke-virtual {v2}, Landroid/app/Activity;->getFilesDir()Ljava/io/File;\n    move-result-object v2\n    new-instance v3, Ljava/io/File;\n    const-string v1, "ff7fs"\n    invoke-direct {v3, v2, v1}, Ljava/io/File;-><init>(Ljava/io/File;Ljava/lang/String;)V\n    invoke-virtual {v3}, Ljava/io/File;->getPath()Ljava/lang/String;\n    move-result-object v2\n    invoke-direct {v1, v2}, Ljava/io/File;-><init>(Ljava/lang/String;)V\n    invoke-virtual {v1}, Ljava/io/File;->mkdirs()Z\n    new-instance v1, Ljava/io/File;\n    iget-object v2, p0, Lcom/epicgames/ue4/Ff7fsJoinDialog;->activity:Landroid/app/Activity;\n    invoke-virtual {v2}, Landroid/app/Activity;->getFilesDir()Ljava/io/File;\n    move-result-object v2\n    new-instance v3, Ljava/io/File;\n    const-string v1, "ff7fs/mp_host.flag"\n    invoke-direct {v3, v2, v1}, Ljava/io/File;-><init>(Ljava/io/File;Ljava/lang/String;)V\n    invoke-virtual {v3}, Ljava/io/File;->getPath()Ljava/lang/String;\n    move-result-object v2\n    invoke-direct {v1, v2}, Ljava/io/File;-><init>(Ljava/lang/String;)V\n    invoke-virtual {v1}, Ljava/io/File;->delete()Z\n    new-instance v1, Ljava/io/FileOutputStream;\n    iget-object v2, p0, Lcom/epicgames/ue4/Ff7fsJoinDialog;->activity:Landroid/app/Activity;\n    invoke-virtual {v2}, Landroid/app/Activity;->getFilesDir()Ljava/io/File;\n    move-result-object v2\n    new-instance v3, Ljava/io/File;\n    const-string v1, "ff7fs/join_url.txt"\n    invoke-direct {v3, v2, v1}, Ljava/io/File;-><init>(Ljava/io/File;Ljava/lang/String;)V\n    invoke-virtual {v3}, Ljava/io/File;->getPath()Ljava/lang/String;\n    move-result-object v2\n    invoke-direct {v1, v2}, Ljava/io/FileOutputStream;-><init>(Ljava/lang/String;)V\n    invoke-virtual {v0}, Ljava/lang/String;->getBytes()[B\n    move-result-object v2\n    invoke-virtual {v1, v2}, Ljava/io/FileOutputStream;->write([B)V\n    invoke-virtual {v1}, Ljava/io/FileOutputStream;->close()V\n    new-instance v1, Ljava/lang/StringBuilder;\n    invoke-direct {v1}, Ljava/lang/StringBuilder;-><init>()V\n    const-string v2, "{\\"server_url\\":\\""\n    invoke-virtual {v1, v2}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;\n    invoke-virtual {v1, v0}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;\n    const-string v2, "\\"}\\n"\n    invoke-virtual {v1, v2}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;\n    invoke-virtual {v1}, Ljava/lang/StringBuilder;->toString()Ljava/lang/String;\n    move-result-object v1\n    new-instance v2, Ljava/io/FileOutputStream;\n    iget-object v3, p0, Lcom/epicgames/ue4/Ff7fsJoinDialog;->activity:Landroid/app/Activity;\n    invoke-virtual {v3}, Landroid/app/Activity;->getFilesDir()Ljava/io/File;\n    move-result-object v3\n    new-instance v4, Ljava/io/File;\n    const-string v1, "ff7fs/mp_client.json"\n    invoke-direct {v4, v3, v1}, Ljava/io/File;-><init>(Ljava/io/File;Ljava/lang/String;)V\n    invoke-virtual {v4}, Ljava/io/File;->getPath()Ljava/lang/String;\n    move-result-object v3\n    invoke-direct {v2, v3}, Ljava/io/FileOutputStream;-><init>(Ljava/lang/String;)V\n    invoke-virtual {v1}, Ljava/lang/String;->getBytes()[B\n    move-result-object v3\n    invoke-virtual {v2, v3}, Ljava/io/FileOutputStream;->write([B)V\n    invoke-virtual {v2}, Ljava/io/FileOutputStream;->close()V\n    new-instance v2, Ljava/io/FileOutputStream;\n    iget-object v3, p0, Lcom/epicgames/ue4/Ff7fsJoinDialog;->activity:Landroid/app/Activity;\n    invoke-virtual {v3}, Landroid/app/Activity;->getFilesDir()Ljava/io/File;\n    move-result-object v3\n    new-instance v4, Ljava/io/File;\n    const-string v1, "ff7fs/mp_ui_dirty.flag"\n    invoke-direct {v4, v3, v1}, Ljava/io/File;-><init>(Ljava/io/File;Ljava/lang/String;)V\n    invoke-virtual {v4}, Ljava/io/File;->getPath()Ljava/lang/String;\n    move-result-object v3\n    invoke-direct {v2, v3}, Ljava/io/FileOutputStream;-><init>(Ljava/lang/String;)V\n    const/16 v3, 0x31\n    invoke-virtual {v2, v3}, Ljava/io/FileOutputStream;->write(I)V\n    invoke-virtual {v2}, Ljava/io/FileOutputStream;->close()V\n    :try_end_0\n    .catch Ljava/lang/Throwable; {:try_start_0 .. :try_end_0} :catch_0\n    :catch_0\n    return-void\n.end method\n'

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

    text += "\n.method public static native ff7fsHostOnCreate(Landroid/app/Activity;)V\n.end method\n\n.method public static ff7fsShowJoinDialog()V\n    .locals 1\n    sget-object v0, Lcom/epicgames/ue4/GameActivity;->a1:Lcom/epicgames/ue4/GameActivity;\n    invoke-static {v0}, Lcom/epicgames/ue4/Ff7fsJoinDialog;->show(Landroid/app/Activity;)V\n    return-void\n.end method\n"
    (base_dir / "smali_classes2" / "com" / "epicgames" / "ue4" / "Ff7fsJoinDialog.smali").write_text(JOIN_DIALOG_SMALI.lstrip(), encoding="utf-8")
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
