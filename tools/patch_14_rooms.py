from pathlib import Path

mp = Path("server/mp_state.py")
s = mp.read_text(encoding="utf-8")
s = s.replace("ERR_ROOM_LOAD = 302122", "ERR_ROOM_LOAD = 302122\nERR_ROOM_CREATE = 302123\nROOM_UDP_PORTS: dict[str, int] = {}", 1)
s = s.replace('"upper_max_member_counts": [75, 75, 75, 75, 18, 18],', '"upper_max_member_counts": [2, 2, 2, 2, 2, 2],', 1)
s = s.replace(
    '        team_type = int(req.get("team_type", 1))\n        max_members = int(req.get("max_member_count", 75 if bm_id != 14 else 18))',
    '        team_type = 1 if int(req.get("team_type", 1)) == 1 else 3\n'
    '        if sum(1 for r in ROOMS.values() if r.team_type == team_type) >= 7:\n'
    '            return ERR_ROOM_CREATE, None, side_notifs\n'
    '        pool = range(7777, 7784) if team_type == 1 else range(7784, 7791)\n'
    '        free_port = next((p for p in pool if p not in ROOM_UDP_PORTS.values()), None)\n'
    '        if free_port is None:\n'
    '            return ERR_ROOM_CREATE, None, side_notifs\n'
    '        max_members = 2',
    1,
)
s = s.replace('is_filled_bot=bool(req.get("is_filled_bot", True)),', 'is_filled_bot=True,', 1)
s = s.replace('        ROOMS[key] = room\n        PLAYER_ROOM[host_id] = key', '        ROOMS[key] = room\n        ROOM_UDP_PORTS[key] = free_port\n        PLAYER_ROOM[host_id] = key', 1)
s = s.replace('ROOMS.pop(room.room_key, None)', 'ROOMS.pop(room.room_key, None); ROOM_UDP_PORTS.pop(room.room_key, None)')
mp.write_text(s, encoding="utf-8")

sv = Path("server/ff7fs_server.py")
t = sv.read_text(encoding="utf-8")
t = t.replace('UDP_RELAY_STATE: dict[str, object] = {', 'UDP_HOST_BY_PID: dict[int, tuple[str, int]] = {}\nUDP_PID_BY_HOST: dict[tuple[str, int], int] = {}\nUDP_PORT_SESSIONS: dict[int, dict] = {p: {"host_pid": 0, "host_ip": "", "guest_addrs": set(), "tr": None} for p in range(7777, 7791)}\nUDP_RELAY_STATE: dict[str, object] = {', 1)
t = t.replace('send_start_notif: bool = True,\n):', 'send_start_notif: bool = True,\n    relay_port: int = 7777,\n):', 1)
t = t.replace('UDP_RELAY_STATE.update({"host_pid": int(host_pid), "host_ip": h_ip, "host_udp_addr": prev, "guest_addrs": set()})', 'UDP_RELAY_STATE.update({"host_pid": int(host_pid), "host_ip": h_ip, "host_udp_addr": prev, "guest_addrs": set()}); UDP_PORT_SESSIONS.get(int(relay_port), {}).update({"host_pid": int(host_pid), "host_ip": h_ip, "guest_addrs": set()})', 1)
t = t.replace('"port": 7777,', '"port": int(relay_port),', 1)
t = t.replace(
    '                r_max = room.max_member_count\n                r_bot = 1 if room.is_filled_bot else 0\n                r_reg = room.matching_region_id',
    '                r_bot = 1\n                r_reg = room.matching_region_id\n                r_port = mp_state.ROOM_UDP_PORTS.get(room.room_key, 7777)',
    1,
)
t = t.replace('override_max_players=r_max, override_fill_bot=r_bot,', 'override_max_players=None, override_fill_bot=r_bot, relay_port=r_port,', 1)
t = t.replace(
    '                if data.startswith(b"FF7H"):\n                    pid_val = int(data[4:].strip() or 0) if data[4:].strip().isdigit() else 0\n                    if pid_val: UDP_RELAY_STATE["host_pid"] = pid_val\n                    UDP_RELAY_STATE["host_ip"], UDP_RELAY_STATE["host_udp_addr"] = addr[0], addr',
    '                if data.startswith(b"FF7H"):\n                    pid_val = int(data[4:].strip() or 0) if data[4:].strip().isdigit() else 0\n                    if pid_val:\n                        UDP_HOST_BY_PID[pid_val] = addr\n                        UDP_PID_BY_HOST[addr] = pid_val\n                        UDP_RELAY_STATE["host_pid"] = pid_val\n                    UDP_RELAY_STATE["host_ip"], UDP_RELAY_STATE["host_udp_addr"] = addr[0], addr',
    1,
)
t = t.replace(
    '        try:\n            await asyncio.get_running_loop().create_datagram_endpoint(_UdpRelay, local_addr=(host, relay_port))\n            print(f"[FF7FS Server] UDP   relay listening on udp://{host}:{relay_port}", flush=True)\n        except OSError as e:\n            print(f"[FF7FS Server] UDP   relay skipped ({e})", flush=True)',
    '        for p_num in range(relay_port, relay_port + 14):\n            try:\n                await asyncio.get_running_loop().create_datagram_endpoint(_UdpRelay, local_addr=(host, p_num))\n            except OSError:\n                pass\n        print(f"[FF7FS Server] UDP   relay listening on udp://{host}:{relay_port}-{relay_port+13}", flush=True)',
    1,
)
sv.write_text(t, encoding="utf-8")
print("Saved & patched successfully.")
