from pathlib import Path

mp = Path("server/mp_state.py")
s = mp.read_text(encoding="utf-8")
s = s.replace(
    '        pool = range(7777, 7784) if team_type == 1 else range(7784, 7791)\n'
    '        free_port = next((p for p in pool if p not in ROOM_UDP_PORTS.values()), None)\n'
    '        if free_port is None:\n'
    '            return ERR_ROOM_CREATE, None, side_notifs\n',
    '        free_port = 7777\n',
    1,
)
mp.write_text(s, encoding="utf-8")

sv = Path("server/ff7fs_server.py")
t = sv.read_text(encoding="utf-8")

old_maps = 'UDP_PORT_SESSIONS: dict[int, dict] = {p: {"host_pid": 0, "host_ip": "", "guest_addrs": set(), "tr": None} for p in range(7777, 7791)}'
new_maps = (
    'UDP_HOST_FOR_GUEST_IP: dict[str, int] = {}\n'
    'UDP_GUEST_TO_HOST: dict[tuple[str, int], int] = {}\n'
    'UDP_GUESTS_BY_HOST: dict[int, set[tuple[str, int]]] = {}'
)
assert old_maps in t, "UDP_PORT_SESSIONS not found"
t = t.replace(old_maps, new_maps, 1)

old_upd = 'UDP_RELAY_STATE.update({"host_pid": int(host_pid), "host_ip": h_ip, "host_udp_addr": prev, "guest_addrs": set()}); UDP_PORT_SESSIONS.get(int(relay_port), {}).update({"host_pid": int(host_pid), "host_ip": h_ip, "guest_addrs": set()})'
new_upd = (
    'UDP_RELAY_STATE.update({"host_pid": int(host_pid), "host_ip": h_ip, "host_udp_addr": prev, "guest_addrs": set()}); '
    'UDP_GUESTS_BY_HOST[int(host_pid)] = set(); '
    '[UDP_HOST_FOR_GUEST_IP.__setitem__((mp_state.PEER_INFO.get(int(gp)) or {}).get("remote_ip", ""), int(host_pid)) for gp in guests]'
)
assert old_upd in t, "UDP_RELAY_STATE.update not found"
t = t.replace(old_upd, new_upd, 1)

t = t.replace('"port": int(relay_port),', '"port": 7777,', 1)

start_marker = "    if relay_port > 0:"
end_marker = '        print(f"[FF7FS Server] UDP   relay listening on udp://{host}:{relay_port}-{relay_port+13}", flush=True)'
i0, i1 = t.index(start_marker), t.index(end_marker) + len(end_marker)

new_relay = """    if relay_port > 0:
        class _UdpRelay(asyncio.DatagramProtocol):
            def connection_made(self, tr):
                self.t = tr

            def datagram_received(self, data, addr):
                if data.startswith(b"FF7H"):
                    pid_val = int(data[4:].strip() or 0) if data[4:].strip().isdigit() else 0
                    if pid_val:
                        old_addr = UDP_HOST_BY_PID.get(pid_val)
                        if old_addr and old_addr != addr:
                            UDP_PID_BY_HOST.pop(old_addr, None)
                        UDP_HOST_BY_PID[pid_val] = addr
                        UDP_PID_BY_HOST[addr] = pid_val
                        UDP_GUESTS_BY_HOST.setdefault(pid_val, set()).discard(addr)
                        UDP_RELAY_STATE["host_pid"] = pid_val
                    UDP_RELAY_STATE["host_ip"], UDP_RELAY_STATE["host_udp_addr"] = addr[0], addr
                    print(f"         [UDP_RELAY:7777] Host registered pid={pid_val} addr={addr}", flush=True)
                    return

                hpid = UDP_PID_BY_HOST.get(addr)
                if hpid:
                    for g in list(UDP_GUESTS_BY_HOST.get(hpid) or ()):
                        self.t.sendto(data, g)
                    return

                target_hpid = UDP_GUEST_TO_HOST.get(addr) or UDP_HOST_FOR_GUEST_IP.get(addr[0]) or int(UDP_RELAY_STATE.get("host_pid") or 0)
                if target_hpid:
                    UDP_GUEST_TO_HOST[addr] = target_hpid
                    gs = UDP_GUESTS_BY_HOST.setdefault(target_hpid, set())
                    if addr not in gs:
                        gs.add(addr)
                        print(f"         [UDP_RELAY:7777] Guest connected addr={addr} -> host_pid={target_hpid}", flush=True)
                    hudp = UDP_HOST_BY_PID.get(target_hpid) or UDP_RELAY_STATE.get("host_udp_addr")
                    if hudp:
                        self.t.sendto(data, hudp)

        try:
            await asyncio.get_running_loop().create_datagram_endpoint(_UdpRelay, local_addr=(host, relay_port))
            print(f"[FF7FS Server] UDP   relay listening on udp://{host}:{relay_port} (14-room mux)", flush=True)
        except OSError as e:
            print(f"[FF7FS Server] UDP   relay skipped ({e})", flush=True)"""

t = t[:i0] + new_relay + t[i1:]
sv.write_text(t, encoding="utf-8")
print("Option A UDP 7777 14-room mux patched OK")
