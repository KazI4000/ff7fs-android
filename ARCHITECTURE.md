# Architecture — FF7FS Flatscreen Android

- **Native JNI Host (`quest_host/`):** `ff7fs_host.c` extracts `mods.tar` and `python.tar` into the app's multi-user `files/` directory, links the `1.0.28` OBB DLC pak, and launches `server/ff7fs_server.py` on `127.0.0.1:18080` (or LAN `0.0.0.0:18080`).
- **Engine & APK Patches (`patches/`):** `patch_libue4_android.py` adapts UE4 to flatscreen wide aspect ratios (`16:9`–`21:9`), `patch_android.py` wires permissions/activities, and `.lua.patch` diffs add Title Screen MP/PvE/Host/Join/Save Backup controls and native bot AI.
- **Gameplay Modules (`mods/`):** `ExtractionDirector.lua` drives PvE Extraction contracts (**HVT**, **4 Kills**, or **3 Supply Chests**), dynamic Extraction Zone (`EZ`) waypoints, and the 45s exfil ambush hold.
- **Embedded Server (`server/`):** `ff7fs_server.py` + `lobby.py` serve HTTP/UDP matchmaking, private rooms, `player.json` persistence, Gil/Moogle payouts, Bangle Mastery, and Season Pass progression.
