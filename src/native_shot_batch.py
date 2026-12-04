"""Relocate the existing native shot pass into one checked PRG mapping."""
from hashlib import sha256


START = 0xB50E
END = 0xB631
BATCH = 0xDB2F
TRAMPOLINE = 0xFD86
BODY_SHA256 = "47f52b5d4daa9541e99b67f96c231df96b1b920f0f1f737ad29aea8b942b8e2a"


def address(value):
    return value.to_bytes(2, "little")


def jump(opcode, target):
    return bytes((opcode,)) + address(target)


def offset(bank, cpu):
    return 16 + 8192 * bank + (cpu & 0x1FFF)


def assembly_inputs(rom, bubble_entry, unrolled, hit_entry, dry_fast_path=False,
                    table_geometry=False, fast_shot_scan=False, shared_scan=None,
                    fast_draw_addr=None, late_slot=False, direct_draw_tail=False):
    start = offset(5, START)
    body = bytearray(rom[start:start+END-START])
    if sha256(body).hexdigest() != BODY_SHA256:
        raise ValueError("Unexpected native projectile block")
    # Both living players leave EE=0 in a dry room when neither is in
    # fire form. Reproduce that whole pass, including its output flags.
    dry = bytes.fromhex(
        "a5 0a f0 18 a5 e5 05 e6 c9 02 b0 10 ad 5a 07 0d 5b 07 "
        "30 08 a2 00 86 ee a5 0a 18 60"
    ) if dry_fast_path else b""
    mask_init = bytes.fromhex("a9 ff 8d a0 62") if fast_shot_scan else b""
    relocated = BATCH + len(dry) + len(mask_init) + 10
    gate = relocated + len(body)
    # Keep the native phase and empty-slot gate. On contact only, the
    # existing hit callback selects bank 6 and then restores bank 2.
    prefix = bytes.fromhex("a5 09 4a b0 0f a5 0f 05 10 05 11 05 12 05 13 f0 03")
    use_tail_draw = fast_draw_addr is not None and not fast_shot_scan
    scan = gate + len(prefix) + (6 if use_tail_draw else 4)
    if use_tail_draw:
        prefix += jump(0x4C, scan) + jump(0x4C, fast_draw_addr)
    else:
        prefix += jump(0x4C, scan) + b"\x60"
    # Relative transfers stay in the contiguous relocated block. Only
    # these absolute transfers need to change. The animation data still
    # lives in the same $A000 PRG pair, which is never switched here.
    transfers = {
        0xB568: jump(0x20, relocated + 0xB592 - START),
        0xB56D: jump(0x20, relocated + 0xB592 - START),
        0xB574: jump(0x4C, bubble_entry),
        0xB5DC: jump(0x20, 0xDA00) + jump(0x4C, relocated + 0xB5E9 - START),
        0xB5F1: jump(0x4C, relocated + 0xB5FD - START),
        0xB604: jump(0x4C if use_tail_draw else 0x20, gate),
    }
    if table_geometry:
        transfers[0xB5EB] = jump(0x20, 0xC800)
    for cpu, code in transfers.items():
        begin = cpu - START
        body[begin:begin+len(code)] = code

    entry = relocated + 1
    driver = mask_init + b"\xa2\x01" + jump(0x20, entry) + b"\xa2\x00" + jump(0x4C, entry)
    definitions = f"ShotState = $2C\nResidentEnemyHitEntry = ${hit_entry:04X}\n"
    if unrolled:
        from projectile_scan import assembly, native_batch_wrapper

        if fast_shot_scan and shared_scan is not None:
            worker = native_batch_wrapper(
                scan, shared_scan['ScanSharedEntry'], shared_scan['ScanSlowResume'],
                tail_draw=fast_draw_addr)
        else:
            worker = assembly(masked=fast_shot_scan, fast_reject=fast_shot_scan,
                              native_batch=True, late_slot=late_slot,
                              draw_tail=fast_draw_addr if direct_draw_tail else None)
            worker = worker.replace(".org $C925", f".org ${scan:04X}", 1)
            if use_tail_draw and not direct_draw_tail:
                # Tail-jump straight into Bank-2 FastDrawFireball (saves JSR+RTS+$83A4 on every shot).
                worker = worker.replace(
                    "ScanReturn:\n    LDX $0B\n    RTS",
                    f"ScanReturn:\n    LDX $0B\n    JMP ${fast_draw_addr:04X}",
                ).replace(
                    "ScanEnd:\n    LDX #$FF\n    STX $01\n    LDX $0B\n    RTS",
                    f"ScanEnd:\n    LDX #$FF\n    STX $01\n    LDX $0B\n    JMP ${fast_draw_addr:04X}",
                )
    else:
        from pathlib import Path

        source = Path(__file__).with_name("fireball_enemy_loop.asm").read_text()
        worker = source.replace(".org $D7FA", f".org ${scan:04X}", 1)
        worker = worker.replace("JSR $D85D", "JSR ResidentEnemyHitEntry")
    return dry + driver + body + prefix, definitions + worker


SHOT_CALLERS = (0xACFD, 0xAD07)


def install(rom, batch, install_reserved, water_gate=None):
    # The original fractional tail restored bank 6 itself. Its unmapped
    # callers still use the original entry. This copy preserves the same
    # result and flags while retaining the encompassing bank-2 mapping.
    batch += native_fraction_copy(rom, BATCH + len(batch))
    destination = offset(2, BATCH)
    if len(batch) > 0xDE00-BATCH or rom[destination:destination+len(batch)] != b"\xff"*len(batch):
        raise ValueError("Batched native shots overlap bank-2 code")
    tramp = offset(7, TRAMPOLINE)
    if rom[tramp:tramp+11] != b"\xea"*11:
        raise ValueError("Batched native shots overlap fixed-bank code")
    rom[destination:destination+len(batch)] = batch
    rom[tramp:tramp+11] = bytes.fromhex("a9 02 8d 00 c0") + jump(0x20, BATCH) + jump(0x4C, 0x8DB1)
    resume = jump(0x4C, SHOT_CALLERS[1])
    if water_gate is None:
        gate = jump(0x20, TRAMPOLINE) + resume + b"\xea"*4
    else:
        # Gate receives the native first-owner index. Dry passes stay in
        # the original PRG mapping and use the native per-owner entries.
        gate = b"\xa2\x01" + jump(0x20, water_gate) + resume + b"\xea"*2
    install_reserved(*SHOT_CALLERS, gate)


def water_only_dispatch():
    # Both branches return via the original main-loop caller.
    return bytes.fromhex("a5 0a f0 08 20 0f b5 a2 00 4c 0f b5") + jump(0x4C, TRAMPOLINE)


def native_fraction_copy(rom, destination):
    fractional = offset(2, 0xC900)
    fraction = bytearray(rom[fractional:fractional+0x25])
    for index in (0x1C, 0x22):
        if fraction[index:index+3] != bytes.fromhex("4c e8 f5"):
            raise ValueError("Unexpected native fractional return")
        fraction[index:index+3] = bytes.fromhex("a9 06 60")
    flight_tail = offset(2, 0xDA71)
    if rom[flight_tail:flight_tail+3] != bytes.fromhex("4c 00 c9"):
        raise ValueError("Unexpected native flight fractional transfer")
    rom[flight_tail:flight_tail+3] = jump(0x4C, destination)
    return fraction
