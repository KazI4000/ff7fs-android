from pathlib import Path

# 1. Bump AndroidManifest.xml to 1.4.11 (10411)
manifest = Path("quest_prep/app/AndroidManifest.xml")
ms = manifest.read_text(encoding="utf-8")
ms = ms.replace('android:versionCode="10410"', 'android:versionCode="10411"')
ms = ms.replace('android:versionName="1.4.10"', 'android:versionName="1.4.11"')
manifest.write_text(ms, encoding="utf-8")

# 2. Update README.md Multiplayer section with full EU/UK Relay + Public & Private Match instructions
readme = Path("README.md")
rs = readme.read_text(encoding="utf-8")

old_mp = """## How to Use Multiplayer (Alpha)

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
2. Enter the Lobby, pick a matching region queue (**EU**, **NA**, or **ASIA**), and ready up with other online players."""

new_mp = """## How to Use Multiplayer (Public Relay, Private Rooms & LAN)

> **🌍 Current Server Region — EU / UK Only (`145.241.240.124:18080`):**
> The public Oracle Cloud relay is currently hosted in **EU / UK**. Players outside Europe (NA, South America, Asia, Oceania) are **very welcome to join and help test**, but please expect **high ping / latency** until dedicated regional relays are added in your region.
>
> **✅ No Game APK Rebuild Required:** All multiplayer relay improvements run server-side on `145.241.240.124:18080` (`UDP 7777`)—existing v1.4.5+ game installs work immediately!

### Option A: Public Internet Matchmaking (EU / UK Relay — Recommended)
1. **Connect to the Public Relay (either method works):**
   - **In-Game Title Screen:** Tap **MULTIPLAYER** -> **JOIN**, tap **Use Oracle Public Relay (`http://145.241.240.124:18080`)** (or enter `http://145.241.240.124:18080`), and tap **Connect**.
   - **Via FF7FS Android Setup:** Open **FF7FS Android Setup**, select **Join** under **Multiplayer Mode**, confirm `http://145.241.240.124:18080`, and tap **Open the game**.
2. **Enter the Lobby & Select Region:**
   - Tap the Title screen to enter the online Lobby.
   - Set your matchmaking region to **EU** (all players currently share the EU/UK relay pool).
3. **Queue Together:**
   - Pick **Solo** or **Trio** and tap **Play** within ~60 seconds of other online players.
   - The relay automatically pairs queued players into one ListenServer match over `UDP 7777` and fills remaining slots with AI bots (`fill_bot=1`).

### Option B: Private Match Rooms (1v1 & Co-op with Friends)
The public relay hosts up to **14 concurrent on-demand Private Rooms** (**7 × 1v1** and **7 × Co-op**, 2 human players per room + AI bot fill, all routed over `UDP 7777`):
1. Connect both devices to `http://145.241.240.124:18080` (same steps as Option A).
2. **Host Device:** Open **Private Match -> Create Room**:
   - Choose **Solo** for **1v1** (`Team 1` vs `Team 2` + AI bots).
   - Choose **Trio** for **Co-op** (`Team 1` duo + AI bots).
   - Share the **6-digit Room Key** shown on screen.
3. **Guest Device:** Open **Private Match -> Join Room**, enter the **6-digit Room Key**, and wait for the Host to tap **Start**.

### Option C: Local Phone-to-Phone (Same Wi-Fi LAN or Tailscale)
1. **Host Device:** On the Title screen, tap **MULTIPLAYER** -> **HOST** and note the `http://<your-ip>:18080` URL displayed on screen.
2. **Joining Device(s):** Connect to the same Wi-Fi network (or Tailscale tailnet), tap **MULTIPLAYER** -> **JOIN**, enter `http://<host-ip>:18080`, and enter the Lobby."""

assert old_mp in rs, "Could not find old_mp block in README.md"
rs = rs.replace(old_mp, new_mp, 1)
readme.write_text(rs, encoding="utf-8")

# 3. Prepend v1.4.11 entry to CHANGELOG.md
cl = Path("CHANGELOG.md")
cs = cl.read_text(encoding="utf-8")
v1411_entry = """## [FF7FS Android Setup v1.4.11](https://github.com) — 2026-12-30

### Added
- **14-Room UDP 7777 Multiplexed Relay (`server/mp_state.py`, `server/ff7fs_server.py`):** Configured on-demand Private Rooms into **7 × 1v1** (`team_type = 1`, `Team 1` vs `Team 2`) and **7 × Co-op** (`team_type = 3`, `Team 1` duo), capped at `max_member_count = 2` with automatic AI bot fill (`is_filled_bot = True`), and multiplexed all rooms over `UDP 7777` (`UDP_HOST_BY_PID` / `UDP_GUESTS_BY_HOST`) with zero Oracle VCN firewall changes or APK rebuilds.
- **Automated Live & Stress Verification (`tools/test_live_14_rooms.py`, `tools/stress_test_14_rooms.py`):** Added end-to-end automated functional and 28-account capacity/UDP burst verification scripts against `145.241.240.124:18080` and verified live 2-device gameplay (`Honor 400 Pro` + `Amazon Fire Max`).

### Changed
- **Documentation & Regional Relay Notice (`README.md`):** Updated multiplayer setup instructions covering **Public Internet Matchmaking (`EU` queue)**, **Private Match Rooms (`1v1` & `Co-op`)**, **LAN/Tailscale**, and noted that the public relay (`145.241.240.124:18080`) is currently hosted in **EU / UK** (players outside Europe are welcome to test, with higher ping until additional regional relays launch).

"""
cs = cs.replace("All notable changes to **FF7FS Android** are documented in this file.\n\n", "All notable changes to **FF7FS Android** are documented in this file.\n\n" + v1411_entry, 1)
cl.write_text(cs, encoding="utf-8")
print("Updated AndroidManifest.xml, README.md, and CHANGELOG.md to v1.4.11")
