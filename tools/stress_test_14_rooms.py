import base64, concurrent.futures, json, socket, sys, tarfile, tempfile, time, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "server"))

tmp = tempfile.mkdtemp(prefix="ff7fs_msgpack_")
tgz = ROOT / "runtime" / "python-android" / "downloads" / "msgpack-1.2.4.tar.gz"
if tgz.is_file():
    with tarfile.open(tgz, "r:gz") as tf:
        for m in tf.getmembers():
            if m.name.startswith("msgpack-1.2.4/msgpack/") and m.name.endswith(".py"):
                m.name = m.name.removeprefix("msgpack-1.2.4/")
                tf.extract(m, tmp)
    sys.path.insert(0, tmp)

import msgpack, ninja_codec

HOST = "145.241.240.124"
BASE = f"http://{HOST}:18080"

def mp_call(sess: tuple[str, str, int], path: str, data: dict) -> dict:
    sid, tok, _ = sess
    raw = msgpack.packb({"path": f"lobby{path}", "data": data}, use_bin_type=True)
    body = ninja_codec.ninja_encrypt(raw, tok)
    req = urllib.request.Request(
        f"{BASE}{path}",
        data=body,
        headers={"Cookie": f"st_session={sid}", "X-FF7FS-Session": sid, "Content-Type": "application/octet-stream"},
        method="POST",
    )
    resp = urllib.request.urlopen(req, timeout=6.0).read()
    _, plain = ninja_codec.ninja_verify_and_decrypt(resp, tok)
    return msgpack.unpackb(plain, raw=False)

def login(uuid_str: str) -> tuple[str, str, int]:
    req = urllib.request.Request(
        f"{BASE}/bridge/session",
        data=json.dumps({"UUID": uuid_str, "accountName": uuid_str}).encode(),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    res = json.loads(urllib.request.urlopen(req, timeout=6.0).read())
    tok = ninja_codec.derive_shared_token(res["sharedSecurityKey"], res["nativeSessionId"])
    upd_raw = msgpack.packb({"path": "auth/session/update", "data": {"native_session_id": res["nativeSessionId"]}}, use_bin_type=True)
    upd_req = urllib.request.Request(f"{BASE}/session/update", data=base64.b64encode(upd_raw), method="POST")
    upd_res = msgpack.unpackb(base64.b64decode(urllib.request.urlopen(upd_req, timeout=6.0).read()), raw=False)
    sid = upd_res["data"]["session_id"]
    cert = mp_call((sid, tok, 0), "/auth/certify", {})
    return sid, tok, int(cert["data"]["st_player_id"])

t0 = time.perf_counter()
print("[1/4] Logging in 28 stress-test accounts (14 hosts + 14 guests)...")
with concurrent.futures.ThreadPoolExecutor(max_workers=14) as ex:
    accounts = list(ex.map(login, [f"stress-u-{i:02d}" for i in range(28)]))

rooms = []
try:
    print("[2/4] Opening all 14 concurrent rooms (7x 1v1 + 7x Co-op)...")
    for idx in range(14):
        ttype = 1 if idx < 7 else 3
        exp_teams = [1, 2] if ttype == 1 else [1, 1]
        hs, gs = accounts[idx * 2], accounts[idx * 2 + 1]
        key = mp_call(hs, "/room/check", {})["data"]["room_matching_key"]
        cr = mp_call(hs, "/room/create", {"team_type": ttype, "battle_mode_id": 6, "room_matching_map_id": 1, "is_filled_bot": False})
        assert cr["state_code"] == 0, f"Room {idx} create failed: {cr}"
        jn = mp_call(gs, "/room/join", {"room_matching_key": key})
        assert jn["state_code"] == 0, f"Room {idx} join failed: {jn}"
        ld = mp_call(hs, "/room/load", {})["data"]
        assert ld["max_member_count"] == 2 and ld["is_filled_bot"] is True and ld["team_numbers_of_room_matching_member"] == exp_teams, ld
        rooms.append((idx, ttype, key, hs, gs))

    print("[3/4] Testing quota enforcement (8th 1v1 & 8th Co-op must reject with 302123)...")
    ov_1v1 = login("stress-overflow-1v1")
    ov_coop = login("stress-overflow-coop")
    assert mp_call(ov_1v1, "/room/create", {"team_type": 1})["state_code"] == 302123
    assert mp_call(ov_coop, "/room/create", {"team_type": 3})["state_code"] == 302123
    print("      Quota enforcement OK (7/7 1v1 + 7/7 Co-op active, 8th rejected with 302123)")

    print("[4/4] Stress-testing 200-packet bidirectional UDP 7777 burst...")
    h_sock, g_sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM), socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    h_sock.settimeout(2.0); g_sock.settimeout(2.0)
    try:
        hs, gs = rooms[-1][3], rooms[-1][4]
        mp_call(gs, "/entry/register", {})
        mp_call(hs, "/entry/register", {})
        time.sleep(0.35)
        h_sock.sendto(f"FF7H{hs[2]}".encode(), (HOST, 7777))
        time.sleep(0.15)
        rtts = []
        ok_pkts = 0
        for seq in range(100):
            ts = time.perf_counter()
            payload = f"PING_{seq}".encode()
            g_sock.sendto(payload, (HOST, 7777))
            got_h, _ = h_sock.recvfrom(256)
            assert got_h == payload
            h_sock.sendto(f"PONG_{seq}".encode(), (HOST, 7777))
            got_g, _ = g_sock.recvfrom(256)
            assert got_g == f"PONG_{seq}".encode()
            rtts.append((time.perf_counter() - ts) * 1000.0)
            ok_pkts += 2
        avg_rtt = sum(rtts) / len(rtts)
        p95_rtt = sorted(rtts)[int(len(rtts) * 0.95)]
        print(f"      UDP 7777 burst OK: {ok_pkts}/200 packets delivered (0% loss) | avg RTT={avg_rtt:.1f}ms, p95 RTT={p95_rtt:.1f}ms")
    finally:
        h_sock.close(); g_sock.close()
finally:
    for _, _, _, hs, gs in rooms:
        try: mp_call(gs, "/room/leave", {})
        except Exception: pass
        try: mp_call(hs, "/room/leave", {})
        except Exception: pass

# Verify slots freed after teardown
recheck = mp_call(accounts[0], "/room/create", {"team_type": 1})
assert recheck["state_code"] == 0, f"Slot leak after teardown: {recheck}"
mp_call(accounts[0], "/room/leave", {})
elapsed = time.perf_counter() - t0
print(f"STRESS TEST COMPLETE in {elapsed:.1f}s: 14/14 rooms, overflow guard, 200-pkt UDP burst, and 0-leak teardown PASSED!")
