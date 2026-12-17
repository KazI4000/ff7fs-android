<p align="center">
  <img src="docs/images/logo.png" width="380" alt="FF7FS Android Preservation">
</p>

# FF7: The First Soldier — Offline Preservation for Android

[![Support on Ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/lewiskvincent95701)

> **AI Assistance Disclosure:** AI tools were used during the development of this project (including code generation, reverse-engineering analysis, and documentation). If you prefer not to use AI-assisted software, please take note before downloading or contributing.> 


Anti-Piracy Stance & Open Letter to Square Enix & the Community

I do not support piracy. This repository contains zero copyrighted game files, archives, assets, or decryption keys—users must supply their own legitimate backup of v1.0.28 (verify_clean_repo.py strictly enforces a clean repository). To those who have decried this project as piracy or overstepping the mark, I hope you take the time to look at the code and see that I have provided nothing here that harms Square Enix. As a longtime fan who owns most of their Final Fantasy VII catalog on Steam, I hold nothing but respect for their work and wish them the utmost success in the future.

A message to Square Enix, should you ever pay attention to this project:
It has been years since Final Fantasy VII: The First Soldier was shut down, and I have waited patiently for you to do something—anything—with the tremendous hard work your teams poured into this game and its community. Over the last few years, I have watched a thriving, passionate community slowly lose hope and become a shadow of its former self. This preservation project is my gift to them, and it would never have been possible without the dedication and groundwork of others in the community (including the foundational work by p3maker).

I implore Square Enix to work with us. You have a ready, talented, and deeply motivated community willing to do whatever it takes to help make this game a success again.

Offline preservation port of *Final Fantasy VII: The First Soldier* (v1.0.28) for **flatscreen Android devices** (`arm64-v8a`), adapted from [p3maker/ff7fs-vr](https://github.com/p3maker/ff7fs-vr).

## Legal & Game Files Notice
- **Not affiliated with or endorsed by Square Enix or Ateam.**
- **No copyrighted game files, OBBs, DLC paks, or keys are included.** You must supply your own backup of v1.0.28.
- Licensed under **GPL-3.0**.

Quick Install (On-Device BYO Game Data Setup APK)

1. Download ff7fs-android-setup.apk from the Releases page and install it on your Android device (Android 10+, arm64-v8a).
2. Leave your v1.0.28 backup (`.zip` containing `ff7fs-1.0.28.xapk` and `PersistentDownloadDir/`, or a 64-bit `.npbk` / `.vmdk` backup) right in your device's `Download/` folder—no PC extraction, renaming, or manual folder creation required (`Documents/FF7FS/` and `FF7FS/` are also scanned).
3. Open FF7FS Android Setup, grant All Files Access and Install Unknown Apps permissions (the app will restart once after granting permissions), and tap Build and install the game.
	• Note: The first build takes a few minutes and saves a signing key (ff7fs-game-key.p12) in your FF7FS folder—keep this file if you want to update the game in-place later without losing save data.
4. Once finished, launch FINAL FANTASY VII THE FIRST SOLDIER from your app drawer. The embedded Python server starts automatically inside the app with no PC required (the very first launch takes ~10–15 seconds longer while it unpacks the local server).

## In-Game Title Screen Controls (v1.1.0+)

> **⚠️ Multiplayer Alpha Warning:** Phone-to-phone multiplayer (**HOST**, **JOIN**, and relay connections) is currently in **early alpha**. You will very likely run into bugs, connection drops, and desyncs while netcode is being stabilized. Please report reproducible issues on the [Issues](https://github.com/KazI4000/ff7fs-android/issues) tab!
>
> **⚠ Extraction Mode Alpha Warning:** Solo PvE Extraction Mode (**PVE MODE**) is currently in **early alpha** and **has no objectives yet**—players are welcome to test it out and log any issues on the [GitHub Issues](https://github.com/KazI4000/ff7fs-android/issues) page!
- **MULTIPLAYER:** Tap **MULTIPLAYER** on the Title screen (or check the active mode shown next to the version label) to switch between:
  - **SOLO:** Offline local play on `127.0.0.1:18080`.
  - **HOST:** Displays your device's detected Wi-Fi LAN and Tailscale IPv4 URLs (`http:<your-ip>:18080`) so other phones can connect directly with zero PC required.
  - **JOIN:** Opens a native Android input dialog (supporting keyboard & clipboard paste) to enter a host phone's IP or URL.
- **PVE MODE / SOLO BR (Early Alpha):** Tap **PVE MODE** on the Title screen to test Solo PvE Extraction.
  - **⚠ Early Alpha Notice:** Extraction Mode is currently in **early alpha** and **has no objectives yet**—players are welcome to visit and log any issues on the [GitHub Issues](https://github.com/KazI4000/ff7fs-android/issues) page.
- **UPDATE:** Tap **UPDATE** on the Title screen and choose **CHECK NOW** to query the latest signed GitHub release (TLS verified) and install updates via **FF7FS Android Setup**.

## How to Play Offline (Solo)

Everything needed to play solo runs locally on your Android device with **no internet connection required**:

1. **Default Offline Start:** After building and installing the game via **FF7FS Android Setup**, launch **FINAL FANTASY VII THE FIRST SOLDIER**—it starts in **SOLO** mode by default using the embedded local server.
2. **Switch Back from Multiplayer:** If you previously selected **HOST** or **JOIN**, either:
   - Tap **MULTIPLAYER** -> **SOLO** on the in-game Title screen, **or**
   - Open **FF7FS Android Setup**, select **Solo** under **Multiplayer Mode**, and tap **Open game**.
3. **Enter the Lobby & Start a Match:** Tap the Title screen to enter the offline Lobby—all menus (Barracks, Shop, Collection, Chocobo Farm, Season Pass 1–5) and Battle Royale matches with native bots and bosses work completely offline, and your progression saves locally on the device.

## How to Use Multiplayer (Alpha)

You can play together across Android devices on the **same Wi-Fi network (LAN)**, over **Tailscale**, or via the **public Oracle Cloud relay**:

### Option A: Phone-to-Phone (LAN or Tailscale)
1. **On the Host device:**
   - Launch **FF7: The First Soldier** (v1.2.4+ recommended).
   - On the Title screen, tap **MULTIPLAYER** and select **HOST**.
   - Note the `http://<your-ip>:18080` URL displayed on screen (your Wi-Fi LAN IP or Tailscale IP).
   - Enter the Lobby and wait in the matchmaking queue (or start a match).
2. **On each Joining device:**
   - Make sure you are on the **same Wi-Fi network** (or connected to the same **Tailscale** tailnet).
   - On the Title screen, tap **MULTIPLAYER** and select **JOIN**.
   - Enter the host's IP or URL (e.g. `192.168.1.50` or `http://192.168.1.50:18080`) in the popup dialog and tap **Connect**.
   - Tap the screen to enter the Lobby—you will connect to the host's session and queue into the same match.

### Option B: Public Relay (Internet Matchmaking)
1. On the Title screen, tap **MULTIPLAYER** -> **JOIN** and enter the public relay address (`http://145.241.240.124:18080`), or select **Join** inside **FF7FS Android Setup** before launching.
2. Enter the Lobby, pick a matching region queue (**EU**, **NA**, or **ASIA**), and ready up with other online players.

> **Troubleshooting Tips:**
> - If **HOST** shows `http://<your-ip>:18080` or **JOIN** fails to open the dialog, update to **v1.2.4+** in **FF7FS Android Setup** and tap **Build and install the game** once to refresh the native binaries.
> - To return to single-player offline mode at any time, tap **MULTIPLAYER** -> **SOLO** on the Title screen.

## Portable Save Data Backup & Restore (v1.3.9+)

Your player progression (`userdata/multiplayer.db` and `player.json`) is automatically mirrored to `Documents/FF7FS/userdata/` whenever your profile saves:

1. **Export a Portable Backup:** Open **FF7FS Android Setup** and tap **Export Save Backup** to create a timestamped `.zip` archive (`Documents/FF7FS/ff7fs-save-backup-YYYYMMDD-HHMMSS.zip`, plus `ff7fs-save-backup-latest.zip`) containing your save database, `settings.ini`, and `ff7fs-game-key.p12`.
2. **Transfer or Restore on Any Device:** Copy that `.zip` into `Documents/FF7FS/` or `Download/` on your target Android device, open **FF7FS Android Setup**, and tap **Restore Save Backup**.
3. **Load Restored Progress:** Close **FF7: The First Soldier** if it is running, then tap **Open the game**—the embedded server imports your restored save automatically on startup.

## What Changed for Flatscreen Android
- Disabled OpenXR/VR rendering, VR HUD hiding, and VR camera overrides (`patches/apk/patch_android.py`, `patches/lua/`).
- Enabled standard third-person flatscreen camera, touch HUD, and Bluetooth/USB gamepad support (`settings.ini` defaults to `graphics_preset = high`).
- Added a pure-Python Pillow fallback renderer in `mods/paks/build_season_art_pak.py` so Linux/Steam Deck builds work without Windows PowerShell.


## Support & Donations

This preservation project is completely free, open-source (**GPL-3.0**), and includes zero copyrighted game files. If you'd like to support ongoing Android compatibility, multiplayer netcode, and PvE mode development:

- **Ko-fi:** [https://ko-fi.com/lewiskvincent95701](https://ko-fi.com/lewiskvincent95701)

## Changelog

See [CHANGELOG.md](CHANGELOG.md) or the [Releases](https://github.com/KazI4000/ff7fs-android/releases) page for version history.
