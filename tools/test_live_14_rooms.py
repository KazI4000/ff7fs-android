import base64, json, socket, sys, tarfile, tempfile, time, urllib.request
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

def mp_call(sess: tuple[str, str, int], path: str, data: dict, prefix: str = "lobby") -> dict:
    sid, tok, _ = sess
    raw = msgpack.packb({"path": f"{prefix}{path}", "data": data}, use_bin_type=True)
    body = ninja_codec.ninja_encrypt(raw, tok)
    req = urllib.request.Request(
        f"{BASE}{path}",
        data=body,
        headers={"Cookie": f"st_session={sid}", "X-FF7FS-Session": sid, "Content-Type": "application/octet-stream"},
        method="POST",
    )
    resp = urllib.request.urlopen(req, timeout=4.0).read()
    _, plain = ninja_codec.ninja_verify_and_decrypt(resp, tok)
    return msgpack.unpackb(plain, raw=False)

def login(uuid_str: str) -> tuple[str, str, int]:
    req = urllib.request.Request(
        f"{BASE}/bridge/session",
        data=json.dumps({"UUID": uuid_str, "accountName": uuid_str}).encode(),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    res = json.loads(urllib.request.urlopen(req, timeout=4.0).read())
    tok = ninja_codec.derive_shared_token(res["sharedSecurityKey"], res["nativeSessionId"])
    upd_raw = msgpack.packb({"path": "auth/session/update", "data": {"native_session_id": res["nativeSessionId"]}}, use_bin_type=True)
    upd_req = urllib.request.Request(f"{BASE}/session/update", data=base64.b64encode(upd_raw), method="POST")
    upd_res = msgpack.unpackb(base64.b64decode(urllib.request.urlopen(upd_req, timeout=4.0).read()), raw=False)
    sid = upd_res["data"]["session_id"]
    cert = mp_call((sid, tok, 0), "/auth/certify", {}, prefix="auth")
    return sid, tok, int(cert["data"]["st_player_id"])

for mode_name, ttype, exp_guest_team, exp_port in [("1v1", 1, 2, 7777), ("Co-op", 3, 1, 7777)]:
    host_s = login(f"auto-host-{ttype}")
    guest_s = login(f"auto-guest-{ttype}")
    chk = mp_call(host_s, "/room/check", {})["data"]
    assert chk["upper_max_member_counts"] == [2] * 6, chk
    key = chk["room_matching_key"]
    assert mp_call(host_s, "/room/create", {"team_type": ttype, "battle_mode_id": 6, "room_matching_map_id": 1, "is_filled_bot": False})["state_code"] == 0
    assert mp_call(guest_s, "/room/join", {"room_matching_key": key})["state_code"] == 0
    ld = mp_call(host_s, "/room/load", {})["data"]
    assert ld["max_member_count"] == 2 and ld["is_filled_bot"] is True and ld["team_numbers_of_room_matching_member"] == [1, exp_guest_team], ld

    assert mp_call(guest_s, "/entry/register", {})["state_code"] == 0
    assert mp_call(host_s, "/entry/register", {})["state_code"] == 0
    time.sleep(0.5)

    h, g = socket.socket(socket.AF_INET, socket.SOCK_DGRAM), socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    h.settimeout(3.0); g.settimeout(3.0)
    try:
        h.sendto(f"FF7H{host_s[2]}".encode(), (HOST, 7777)); time.sleep(0.2)
        g.sendto(b"GUEST_HELLO", (HOST, exp_port))
        assert h.recvfrom(256)[0] == b"GUEST_HELLO"
        h.sendto(b"HOST_ACK", (HOST, 7777))
        assert g.recvfrom(256)[0] == b"HOST_ACK"
    finally:
        h.close(); g.close()

    mp_call(guest_s, "/room/leave", {})
    mp_call(host_s, "/room/leave", {})
    print(f"[PASS] {mode_name}: host={host_s[2]} teams={ld['team_numbers_of_room_matching_member']} max=2 bot_fill={ld['is_filled_bot']} UDP_{exp_port}=bidirectional_OK")

print("ALL LIVE 14-ROOM & UDP RELAY CHECKS PASSED!")
