# Changelog

All notable changes to **FF7FS Android** are documented in this file.

## [FF7FS Android Setup v1.4.13](https://github.com) — 2026-12-31

### Fixed
- **Guest High-Elevation Floor-Stream Hold (`patches/lua/Battle/BattleSystem.lua.patch`):** Added `MyClass:ff7fsTickGuestFloorStreamHold` to hold descending Guest players below parachute altitude (`loc.Z < 44,000.0`) in `MOVE_Flying` (`Z` pinned) until `ECC_WorldStatic` floor collision streams in within `1,400` units below the player (preventing false floor hits on the Sector 7 slums beneath Midgar Upper Plate), then snap to `floorZ + 95.0` and restore `MOVE_Walking`.

### Added
- **Native UDP 7777 Bidirectional Relay Bridge (`quest_host/ff7fs_host.c`, `patches/lua/System/ConnectionManager.lua.patch`, `patches/config/Engine.ini`, `server/ff7fs_server.py`):** Added a native bidirectional UDP `7777` relay bridge (`wan_fd` <-> `127.0.0.1:7777`), dynamic `ff7fsGetFilesDir()` config/trigger path lookup, `[URL] Port=7777`, and `>1400 B` UDP datagram forwarding so symmetric-NAT/CGNAT mobile phones can host ListenServers reliably over the public relay.
- **Cross-Platform Linux/Bazzite APK Build Support (`bootstrap/build_android.py`, `quest_prep/prep_tools.py`):** Invoked `java -jar apktool` and `javac`/`java` directly when running on Linux/macOS instead of Windows `.bat`/`.exe` wrappers.

## [FF7FS Android Setup v1.4.12](https://github.com) — 2026-12-30

### Fixed
- **Amazon Fire Max & Low-RAM Boot Crash (`patches/apk/patch_android.py`):** Neutralized `GameActivity.onTrimMemory` in smali so early OS memory-trim callbacks during startup no longer dereference uninitialized UE4 pointers (`SIGSEGV` in `nativeOnTrimMemory`).

## [FF7FS Android Setup v1.4.11](https://github.com) — 2026-12-30

### Added
- **14-Room UDP 7777 Multiplexed Relay (`server/mp_state.py`, `server/ff7fs_server.py`):** Configured on-demand Private Rooms into **7 × 1v1** (`team_type = 1`, `Team 1` vs `Team 2`) and **7 × Co-op** (`team_type = 3`, `Team 1` duo), capped at `max_member_count = 2` with automatic AI bot fill (`is_filled_bot = True`), and multiplexed all rooms over `UDP 7777` (`UDP_HOST_BY_PID` / `UDP_GUESTS_BY_HOST`) with zero Oracle VCN firewall changes or APK rebuilds.
- **Automated Live & Stress Verification (`tools/test_live_14_rooms.py`, `tools/stress_test_14_rooms.py`):** Added end-to-end automated functional and 28-account capacity/UDP burst verification scripts against `145.241.240.124:18080` and verified live 2-device gameplay (`Honor 400 Pro` + `Amazon Fire Max`).

### Changed
- **Documentation & Regional Relay Notice (`README.md`):** Updated multiplayer setup instructions covering **Public Internet Matchmaking (`EU` queue)**, **Private Match Rooms (`1v1` & `Co-op`)**, **LAN/Tailscale**, and noted that the public relay (`145.241.240.124:18080`) is currently hosted in **EU / UK** (players outside Europe are welcome to test, with higher ping until additional regional relays launch).

## [FF7FS Android Setup v1.4.6](https://github.com) — 2026-12-28

### Added
- **Step-by-Step Permission Gates & Manual File Picker (`MainActivity.java`):** Split permissions into **Step 1 · All files access** and **Step 2 · Install permission**, added a **Pick file / Change** (`ACTION_OPEN_DOCUMENT`) button on **Step 3 · Game files** that copies `.zip`, `.npbk`, `.vmdk`, `.xapk`, or `.apkm` backups safely into `Documents/FF7FS/`, and gated the build button until permissions and `Android/obb/` write access are verified.
- **Pre-Stage 1 Archive X-Ray & Post-Stage 5 35-Pak Verification (`MainActivity.java`):** Inspects the selected archive *before* Stage 1 (`v1.0.28` base XAPK, all 35 DLC `.pak` files, and `ShaderArchive-Game-GLSL_ES3_1_ANDROID.ushaderbytecode`)—blocking invalid/incomplete archives before `prep_pipeline.py` runs—and verifies all 35 readable `.pak` files exist in `Android/obb/` after install.

## [FF7FS Android Setup v1.4.5](https://github.com) — 2026-12-27

### Fixed
- **Flatscreen Camera Lag, Stop-Tremble & 60 FPS Cap (`patches/lua/Battle/BattleSystem.lua.patch`, `settings.ini`):** Bypassed leftover VR `SpringArm` per-tick overrides and `ff7fsSetVrBattleMode(true)` on flatscreen devices, disabled TAA smear/stop-tremble (`r.DefaultFeature.AntiAliasing=0`, `r.PostProcessAAQuality=0`), raised the frame cap to 60 FPS (`t.MaxFPS=60`, `bSmoothFrameRate=False`), and throttled per-frame world actor scans and redundant bot `RegisterNavigationInvoker` calls.
- **Dynamic Chocobo NavMesh & Spawn Fallback (`patches/apk/patch_android.py`, `patches/lua/Battle/BattleSystem.lua.patch`):** Enabled runtime dynamic NavMesh generation (`RuntimeGeneration=3`) on `StRecastNavMeshDefault` and cleaned up Chocobo spawn fallback timers.
- **Backup Discovery & APK Version Substitution (`quest_prep/app/java/io/github/kazi4000/ff7fsandroid/MainActivity.java`, `quest_prep/prep_pipeline.py`):** Prioritized `.npbk`/`.vmdk` backups over `.zip` archives (credit: yimmy), added 1-level subfolder and `.zip`-wrapped `.npbk` scanning, and fixed `ver_name` substitution for `android:versionName` (`1.4.5`, `versionCode 10405`).

### Changed
- **60s Public Relay Matchmaking & Relay Version Sync (`server/ff7fs_server.py`, `server/mp_db.py`, `patches/lua/Title/TitlePresenter.lua.patch`):** Extended the public relay matchmaking queue (`queue_wait_seconds = 60`) and multi-player Pre-Battle Virtual Lobby wait (`matching_wait_seconds = 60`) to 60 seconds so online players can match together, synced `ff7fs_server.py` `mod_version` dynamically with `AndroidManifest.xml` (`1.4.5`), and added an outdated-relay warning banner on the Title screen.

## [FF7FS Android Setup v1.4.4](https://github.com) — 2026-12-21

### Fixed
- **Slums NavMesh Chunk Name & Release Bump (`patches/apk/patch_android.py`, `quest_prep/`):** Matched the `StRecastNavMeshDefault-Default` chunk name during APK/PAK patching and bumped `ff7fs-android-setup.apk` to `v1.4.4` (`versionCode 10404`).

## [FF7FS Android Setup v1.4.3](https://github.com) — 2026-12-20

### Added
- **One-Tap Public Oracle Relay Onboarding (`server/ff7fs_server.py`, `MainActivity.java`, `tools/deploy_oracle.sh`):** Added `GET /ff7fs/status` live latency and online player-count probing, a one-tap **Use Oracle Public Relay (`145.241.240.124:18080`)** preset inside the Android **JOIN** dialog, and a one-command Oracle Cloud deployment script (`tools/deploy_oracle.sh`).
- **Privacy-Scrubbed Anonymous Crash Telemetry (`server/ff7fs_server.py`, `mods/lua/System/ErrorReporter.lua`):** Added `POST /ff7fs/report_error` and client-side `LUA_ERR` capture with automatic redaction of bearer tokens, session IDs, IPv4 addresses, and local device paths before filing deduplicated GitHub issues.
- **PvE & Laya Runtime Error Hooks (`mods/lua/System/ExtractionDirector.lua`, `mods/lua/System/LayaDirector.lua`):** Wired `ErrorReporter` hooks into the PvE Extraction Director and Laya Director lifecycles so runtime exceptions are captured and reported automatically.
- **Split-APK Packaging & Release Versioning (`quest_prep/`):** Finalized on-device split-APK (`.xapk` / `.apkm`) build support and bumped `ff7fs-android-setup.apk` to `v1.4.3` (`versionCode 10403`).

## [FF7FS Android Setup v1.4.2](https://github.com) — 2026-12-20

### Added
- **Phase 1–3 Server Parity & UDP LAN Discovery (`server/ff7fs_server.py`, `server/lobby.py`, `server/combat_rules.py`, `server/bot_balancer.py`, `server/match_progression.py`):** Added `/ff7fs/server`, `/ff7fs/account` (`psess-*`), `/ff7fs/profile/{export,import}`, `/ff7fs/crosshairs/{get,put}`, `home_background` XMPP stanzas, `PRESERVED_EVENT_IDS`, authoritative match rule modules, and UDP LAN discovery (`FF7FS-PROBE?`).
- **Offline Match Config & `.apkm` Split-Bundle Support (`settings.ini`, `quest_prep/game_apks.py`):** Exposed bot, zone, and monster settings in `settings.ini`, wired them into `/ff7fs/server` and `laya_brain` presets, and added on-device `.apkm` normalization alongside `.xapk`.
- **Offline Loopback Integration Suite (`tests/`):** Added a self-contained `127.0.0.1` loopback integration test suite verifying server endpoints and match flows.

### Fixed
- **Slums Chocobo NavMesh & ListenServer Streaming:** Restored `RecastNavMeshDataChunk_3` (`Default` navmesh) with `StRecastNavMeshDefault=Static` so `CallChocobo` spawns reliably on `MidgarSlumS4`, and skipped `Streaming` sublevels on ListenServer hosts.

## [FF7FS Android Setup v1.4.1](https://github.com) — 2026-12-18

### Fixed
- **On-Screen Touch Controls by Default (`DefaultHudLayout.lua`, `UserSettings.lua`, `settings.ini`):** Fixed missing touch controls (melee attack button, virtual stick, jump, and combat HUD widgets) on first launch and in Standard/Tutorial modes when no custom HUD profile was saved yet (fixes #8). External gamepad users who want to hide touch buttons can still set `hide_touch_controls = true` in `settings.ini`.
- **PvE Extraction Zone & Performance (`mods/lua/System/ExtractionDirector.lua`):** Spawned the Extraction Zone (`EZ`) at the landing zone with a nearby hostile patrol warp, throttled HVT/waypoint polling and `pve_mode.flag` checks, and cleaned up custom HUD widgets on battle reset/dispose.
- **Prep Pipeline Imports (`quest_prep/game_apks.py`, `quest_prep/prep_pipeline.py`):** Updated stale `build_quest` references to `build_android` and fixed DLC file-count reporting in `copy_dlc()`.

> **Note:** If you already saved a HUD layout on an earlier build where touch buttons were off-screen, open **Options -> Customize Layout** and tap **Reset -> Save** after updating.

## [FF7FS Android Setup v1.4.0](https://github.com) — 2026-12-17

### Added
- **PvE Extraction Contract Objectives & Ambush Bonus (`mods/lua/System/ExtractionDirector.lua`):** Complete any contract (**HVT**, **4 Hostile Kills**, or **3 Supply Chests**) to unlock the Extraction Zone (`EZ`), survive the **45s exfil hold + 30s Ambush Wave**, and earn **+2 Bonus Samples** for defeating the Ambush HVT.
- **Multi-User Lua Files Resolver (`ff7fsGetFilesDir()` in `Functions.lua.patch`):** Dynamically resolves `/data/user/<userId>/<pkg>/files` across Android primary users, secondary profiles, and work profiles for `pve_mode.flag`, `ff7fs_pending_result.json`, `ff7fs_lua.log`, and Title Screen triggers.

### Changed
- **Flatscreen Android Docs Sync:** Updated `ARCHITECTURE.md`, `docs/CONTROLS.md`, `docs/TROUBLESHOOTING.md`, and `README*.md` to document the flatscreen Android build pipeline, touch/gamepad controls, and PvE Extraction payouts.


## [FF7FS Android Setup v1.3.9](https://github.com) — 2026-12-17

### Added
- **Portable Save Data Backup & Restore (`MainActivity.java`, `server/mp_db.py`):** Added **Export Save Backup** and **Restore Save Backup** controls in **FF7FS Android Setup** to export or restore player progression (`userdata/multiplayer.db` + `player.json`), `settings.ini`, and `ff7fs-game-key.p12` as portable `.zip` archives in `Documents/FF7FS/`, with automatic crash-safe SQLite mirroring and pending-restore import on game launch.

### Fixed
- **Multi-User & Work Profile Multiplayer Join (`patches/apk/patch_android.py`):** Replaced hardcoded `/data/data/com.square_enix.android_googleplay.ff7fsww/files/ff7fs` paths in `Ff7fsJoinDialog` with `Activity.getFilesDir()` so **JOIN** host URLs work reliably across secondary Android users, work profiles, and parallel spaces.


## [FF7FS Android Setup v1.2.8](https://github.com) — 2026-12-16

### Added
- **Custom App Icon & Header Banner (`docs/images/icon.png`, `docs/images/logo.png`):** Added custom square launcher icon and widescreen banner artwork, and wired `quest_prep/build_prep_app.py` to embed both assets automatically.

### Metadata
- **Version Metadata:** Updated setup APK `versionName` to `1.2.8` (`versionCode` 12).

## [FF7FS Android Setup v1.2.7](https://github.com) — 2026-12-15

### Fixed
- **Lobby & Barracks Chocobo Visibility (`server/lobby.py`):** Updated `/chocobo/preset` to return `harness_item_id`, `saddle_item_id`, `barding_item_id`, `chocobo_color_id`, and `appearance` (preventing `LobbyModel.lua` from clearing `partyChocoboInfo` when `colorId` is missing), and updated `/chocobo/equip` to return `preset_chocobo_id`.
- **In-Match Chocobo Gear, Color & Stats (`server/ff7fs_server.py`):** Serialized the active preset Chocobo profile (`name`, `color_id`, `appearance`, `avatar` gear list, stats, `ability_ids`, and RGB values) into the `"chocobo"` object inside `join.player_data` (`libUE4.so` @ `0x5f3385c`), preventing matches from falling back to a default Chocobo.
- **In-Match Weapon & Vehicle Skins (`server/ff7fs_server.py`):** Serialized equipped melee/ranged weapon skins under `"weapon": {"skin": [...]}` and vehicle skins under `"vehicle": {"skin": [...]}` inside `join.player_data` (`libUE4.so` @ `0x5f33450`), fixing missing cosmetics such as the Warrior's Buster Sword.

### Metadata
- **Version Metadata:** Updated setup APK `versionName` to `1.2.7` (`versionCode` 11).

> **Note:** After updating the setup app, tap **Build and install the game** once so the embedded server payload is refreshed on your device.

## [FF7FS Android Setup v1.2.6](https://github.comKazI4000/ff7fs-android/releases/tag/v1.2.6) — 2026-12-15

### Added
- **Universal Android Controller Trigger Support (`patch_libue4_android.py`):** Enabled digital `Gamepad_LeftTrigger` and `Gamepad_RightTrigger` threshold events across all Android controllers (NOPing the hardcoded Xbox/SteelSeries `bTriggersUseThreshold` guards at `0x3e02784` and `0x3e027e4`) alongside `AXIS_BRAKE` (`23`) -> `AXIS_LTRIGGER` (`17`) and `AXIS_GAS` (`22`) -> `AXIS_RTRIGGER` (`18`) remapping so L2/R2 work out of the box on Google Stadia, DualSense, 8BitDo, and Steam Deck / Steam Virtual Gamepad.
- **Configurable Camera & ADS Sensitivity:** Added `camera_sensitivity` and `ads_sensitivity` settings (`settings.ini` / `UserSettings.lua`), live ADS yaw/pitch scaling in `BattleSystem`, and a **Controls & Sensitivity** slider in **FF7FS Android Setup**.
- **Solo PvE Extraction Mode:** Added a **PVE MODE / SOLO BR** toggle on the Title screen (`TitlePresenter`), `ExtractionDirector.lua` match loop, and 4-player combat ruleset routing (`bm_id=2`) in `ff7fs_server.py`.

### Metadata
- **Version Metadata:** Updated setup APK `versionName` to `1.2.6` (`versionCode` 10).

> **⚠ Solo PvE Extraction Mode (Early Alpha):** Extraction Mode is currently in **early alpha** and **has no objectives yet**—players are welcome to test it out and log any bugs or feedback on the [GitHub Issues](https://github.com/KazI4000/ff7fs-android/issues) page.

> **Note:** After updating the setup app, tap **Build and install the game** once so `libUE4.so` and the Lua patches are refreshed on your device.

## [FF7FS Android Setup v1.2.5](https://github.comKazI4000/ff7fs-android/releases/tag/v1.2.5) — 2026-12-14

### Fixed
- **TLS-Verified Release Update Checks:** Bundled Mozilla's CA root certificate store (`server/cacert.pem`) into the embedded Python server payload (with a fallback to `/system/etc/security/cacerts`) so in-game `/releases/latest` checks verify TLS cleanly on Android.
- **HOST Mode Restart Notice:** Updated the in-game **HOST** popup message to clarify that the game app needs to be restarted once after switching to **HOST** so the local server opens LAN/Tailscale access on `0.0.0.0:18080`.
- **App-Private Multiplayer Config:** Removed `/sdcard/FF7FS/mp_client.json` and `/sdcard/Android/data/...` fallback paths so `mp_client.json` is loaded exclusively from app-private storage.
- **OBB Staging Fallback:** Added an app-private `staged_obb` fallback in **FF7FS Android Setup** when `/sdcard/Android/obb` is not directly writable.

## [FF7FS Android Setup v1.2.4](https://github.com/KazI4000/ff7fs-android/releases/tag/v1.2.4) — 2026-12-13

### What's Fixed in v1.2.4
- **In-game HOST IP display:** Migrated runtime IPC files from `/sdcard/FF7FS` to the app's private `files/ff7fs` directory so Android 11+ Scoped Storage no longer blocks reading `device_ips.txt` (replaces `http://<your-ip>:18080` with your device's detected LAN/Tailscale IP).
- **In-game JOIN dialog:** Fixed `open_join_dialog.trigger` and `join_url.txt` IPC permissions so tapping **JOIN** on the title screen reliably opens the Android URL entry dialog.

> **Note:** After updating the setup app, tap **Rebuild / Patch Game** once so the game APK receives the updated `libff7fs_host.so`, Lua patch, and `Ff7fsJoinDialog`.

> **⚠️ Multiplayer Alpha Warning:** Phone-to-phone multiplayer (**HOST**, **JOIN**, and relay connections) is currently in **early alpha**. You will very likely run into bugs, connection drops, and desyncs while netcode is being stabilized.


## [v1.2.3 - In-Game Join Host Dialog](https://github.com/KazI4000/ff7fs-android/releases/tag/v1.2.3) — 2026-12-13

Fixes in-game JOIN button so tapping JOIN opens the native Host IP/URL entry dialog directly inside the game.


## [v1.2.2 — Fix TitlePresenter Lua Patch Context for Clean v1.0.28 Rebuilds](https://github.com/KazI4000/ff7fs-android/releases/tag/v1.2.2) — 2026-12-13

### Changes
- **Lua Patch Fix**: Rebuilt `TitlePresenter.lua.patch` against clean vanilla v1.0.28 context lines so on-device game patching succeeds without context mismatch errors.
- **Version Metadata**: Updated setup APK `versionName` to `1.2.2` (`versionCode` 6).

> **Note**: No copyrighted game files, archives, or signing keys are included in this release.


## [v1.2.1 — Fix GitHub Update Checker & App Version Metadata](https://github.com/KazI4000/ff7fs-android/releases/tag/v1.2.1) — 2026-12-13

### Changes
- **App Updates (GitHub)**: Fixed the malformed GitHub Releases API URL that prevented in-app update checks from resolving.
- **Version Metadata**: Updated setup APK `versionName` to `1.2.1` (`versionCode` 5).

> **Note**: No copyrighted game files, archives, or signing keys are included in this release.


## [v1.2.0 — Documents/FF7FS Android Setup & Oracle Multiplayer Relay](https://github.com/KazI4000/ff7fs-android/releases/tag/v1.2.0) — 2026-12-13

### Changes
- **Android Setup App (`ff7fs-android-setup.apk`)**: Uses `Documents/FF7FS` by default (with automatic fallback to legacy `FF7FS/`) so files are accessible without root or hidden folder workarounds.
- **Build Pipeline**: Fixed `Style.Step` nested class compilation under D8/R8 and supported `runtime/r8-8.7.18.jar`.
- **Multiplayer & Oracle Relay**: Updated lobby/connection/title Lua patches, host bridge, and Oracle Cloud VM scripts.

> **Note**: No copyrighted game files, archives, or signing keys are included in this release.


## [v1.1.0 — In-Game Phone-to-Phone Multiplayer & Live GitHub Main Updater](https://github.com/KazI4000/ff7fs-android/releases/tag/v1.1.0) — 2026-12-12

### What's New in v1.1.0
- **In-Game Title Multiplayer Selector (MULTIPLAYER button):** Switch between **SOLO**, **HOST** (auto-displays your LAN & Tailscale IPv4), and **JOIN** (native Android input dialog with clipboard paste) right on the FF7FS Title screen.
- **In-Game Live GitHub Updater (UPDATE button):** Pull and hot-reload server & mod updates directly from `KazI4000/ff7fs-android` (`main`) inside the main FF7FS game app.
- **Setup App v1.1.0:** Includes phone-to-phone multiplayer config and GitHub release self-updater.


## [FF7FS Android Setup v1.0.0](https://github.com/KazI4000/ff7fs-android/releases/tag/v1.0.0) — 2026-12-12

Self-contained BYO Game Data Setup APK for flatscreen Android devices (arm64-v8a). Bring your own v1.0.28 backup; zero game files included.
#### [FF7FS Android Setup v1.2.9](https://github.com) — 2026-12-16
* **Ground-Snap Placement (`BattleSystem.lua.patch`):** Fixed loot/crate vertical offsets and raycast start heights so small Shinra boxes (`40.0`), containers (`0.0`), medium Wonder Square stacks (`38.0`), and large Wonder Square stacks (`34.0`) sit flush on the floor without floating or clipping into the ground.
* **Linux / Steam Deck Build Support (`quest_prep/build_prep_app.py`):** Added a pure-Python PNG fallback in `branding()` so `ff7fs-android-setup.apk` compiles cleanly when `Pillow` (`PIL`) is not installed.
* **Version Metadata:** Updated setup APK `versionName` to `1.2.9` (`versionCode` 13).

