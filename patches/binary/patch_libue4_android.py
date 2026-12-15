"""Android controller compatibility patch for libUE4.so (1.0.28).

1. Google Stadia (0x18d1:0x9400) and HID pads mapped via Generic.kl report L2/R2
   on AXIS_BRAKE (23) and AXIS_GAS (22), whereas UE 4.25's JoystickAxisEvent
   bails at `cmp w19, #0x12; b.hi 0x3e06118` and only reads AXIS_LTRIGGER (17)
   and AXIS_RTRIGGER (18).

   Hook 0x3e060c0 (`cmp w19, #0x12`) -> executable cave @ 0x71F9E70 (immediately
   after patch_dynamic_navigation) to normalize 23->17 and 22->18 before the
   switch bounds check, leaving Xbox/PS/Nimbus (17/18) untouched.

2. UE 4.25's FAndroidInputInterface::SendControllerEvents only sets
   DeviceInfo.bTriggersUseThreshold (+0x45) = 1 for 'Xbox Wired Controller',
   'Xbox Wireless Controller', and 'SteelSeries Stratus XL'. For all other
   controllers (including Google Stadia and Steam Virtual Gamepad), it stays 0,
   causing SendControllerEvents (0x3e02784 & 0x3e027e4) to skip emitting
   Gamepad_LeftTrigger and Gamepad_RightTrigger digital button events.

   NOP both `cbz w28` checks (`0x3e02784` and `0x3e027e4`) so analog triggers
   always emit digital button presses/releases past the 0.3f threshold.
"""
from __future__ import annotations

import struct
import sys
from pathlib import Path

_HERE = str(Path(__file__).resolve().parent)
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)
from patch_libue4_nav_world import branch

HOOK = 0x3E060C0
RESUME = HOOK + 4
STUB = 0x71F9E70
ORIGINAL = 0x71004A7F  # cmp w19, #0x12

LTRIGGER_CBZ = 0x3E02784
RTRIGGER_CBZ = 0x3E027E4
CBZ_ORIGINAL = 0x340001BC  # cbz w28, +0x34
ARM64_NOP = 0xD503201F


def patch_android_triggers(data: bytearray) -> None:
    if len(data) < STUB + 32:
        return

    # 1. Enable digital Gamepad_LeftTrigger / Gamepad_RightTrigger threshold events for all controllers
    for off, label in ((LTRIGGER_CBZ, "LeftTrigger"), (RTRIGGER_CBZ, "RightTrigger")):
        cur = struct.unpack_from("<I", data, off)[0]
        if cur == CBZ_ORIGINAL:
            struct.pack_into("<I", data, off, ARM64_NOP)
        elif cur != ARM64_NOP:
            raise ValueError(f"{label} bTriggersUseThreshold check at {hex(off)} does not match expected 1.0.28 instruction")

    # 2. Remap AXIS_BRAKE(23)->LTRIGGER(17) & AXIS_GAS(22)->RTRIGGER(18) in JoystickAxisEvent
    if struct.unpack_from("<I", data, HOOK)[0] != ORIGINAL:
        if struct.unpack_from("<I", data, HOOK)[0] == branch(HOOK, STUB):
            print("[OK] Android triggers: already patched")
            return
        raise ValueError("JoystickAxisEvent hook does not match expected 1.0.28 instruction")

    stub = struct.pack(
        "<8I",
        0x71005E7F,              # cmp  w19, #0x17 (AXIS_BRAKE -> L2)
        0x52800229,              # mov  w9, #0x11  (AXIS_LTRIGGER)
        0x1A930133,              # csel w19, w9, w19, eq
        0x71005A7F,              # cmp  w19, #0x16 (AXIS_GAS -> R2)
        0x52800249,              # mov  w9, #0x12  (AXIS_RTRIGGER)
        0x1A930133,              # csel w19, w9, w19, eq
        ORIGINAL,                # cmp  w19, #0x12
        branch(STUB + 28, RESUME),
    )
    if any(data[STUB:STUB + len(stub)]):
        raise ValueError("Trigger stub padding at 0x71F9E70 is not empty")

    phoff = struct.unpack_from("<Q", data, 32)[0]
    entsize, count = struct.unpack_from("<HH", data, 54)
    for index in range(count):
        offset = phoff + index * entsize
        typ, flags, fileoff, va, _, filesz, memsz, _ = struct.unpack_from("<IIQQQQQQ", data, offset)
        if typ == 1 and (flags & 1) and va + filesz == STUB:
            if fileoff != va or filesz != memsz or STUB + len(stub) > 0x71FA000:
                raise ValueError("Unexpected executable segment layout")
            struct.pack_into("<QQ", data, offset + 32, filesz + len(stub), memsz + len(stub))
            break
    else:
        raise ValueError("Apply patch_dynamic_navigation before patch_android_triggers")

    struct.pack_into("<I", data, HOOK, branch(HOOK, STUB))
    data[STUB:STUB + len(stub)] = stub
    print("[OK] Android triggers: remap AXIS_BRAKE(23)->LTRIGGER(17) & AXIS_GAS(22)->RTRIGGER(18) + enable threshold buttons")
