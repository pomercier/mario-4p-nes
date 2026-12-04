"""Link native call sites, collision workers and character graphics."""

from pathlib import Path
import re

from .assembler import assemble, symbols
from .image import CartridgeImage
from .layout import (
    ENGINE_HOOKS,
    COMPACT_HUD_START,
    COMPACT_HUD_END,
    FIREBAR_DISPATCH_START,
    FIREBAR_DISPATCH_END,
    SPRING_WORKER_START,
    SPRING_WORKER_END,
    BOX_OVERLAP_START,
    BOX_OVERLAP_END,
    CONTACT_MISS_START,
    CONTACT_MISS_END,
    PLAYER_CONTACT_ENTRY_START,
    PLAYER_CONTACT_ENTRY_END,
    ATTRACT_DRAW,
    SCORE_DIGIT_GATE,
    PAIR_HUD_STORES,
    FRAME_EMPTY_ENEMY_GATE,
    SHOT_STATE_BRANCHES,
    SHOT_ENEMY_GATE,
    BRICK_RESPONSE,
    ENEMY_BOX_ACTOR,
    BACKGROUND_BOX_ACTOR,
    BACKGROUND_PROBE_GATE,
    PAIR_DRAW_ENTRY,
    PLAYER_PALETTE_CALL,
    PLAYER_CLIP_GATE,
    FIRE_PALETTE_ENTRY,
    OFFSCREEN_GATE,
    FIREBAR_PALETTE_GATE,
    FIREBAR_EXTRA_TAIL,
    VISIBLE_ENEMY_GATE,
    HUD_TIMING_SPRITE,
    ATTRACT_CAMERA,
    ACTOR_TERRAIN_GATE,
    PLATFORM_CAPTURE_CALL,
    DEMO_CLEAR_CALLS,
    VERTICAL_ENTRY_SITES,
    SPRING_CALLS,
    POWERUP_PICKUP_START,
    POWERUP_PICKUP_END,
    AXE_BRIDGE_START,
    AXE_BRIDGE_END,
    HORIZONTAL_MOTION_START,
    HORIZONTAL_MOTION_END,
    COIN_TALLY_START,
    COIN_TALLY_END,
    BUBBLE_DISPATCH_START,
    BUBBLE_DISPATCH_END,
    DEMO_WORKER_START,
    DEMO_CLEAR_START,
    DEMO_SPRING_START,
    DEMO_SPRING_END,
    engine_hook_offset,
)
from .paths import ROOT


def link_native_routines(image: CartridgeImage, cartridge, output: Path, assembler: str,
                         new_symbols: dict[str, int]) -> None:
    from frame_services import controller_publication
    from sprite_priority import PRIORITY_DMA

    rom = image.data
    priority_offset = 16 + 3 * 8192
    classifier_source = ROOT / 'src/fast_brick_classifier.inc'
    oam_symbols = symbols(output.with_suffix('.oam.lst'))
    score_symbols = symbols(output.with_suffix('.score.lst'))
    frame_symbols = symbols(output.with_suffix('.services.lst'))
    side_symbols = symbols(output.with_suffix('.side.lst'))
    bubble_listing = output.with_suffix('.bubble.lst')
    for bank, address, opcode, name in ENGINE_HOOKS:
        off = engine_hook_offset(bank, address)
        rom[off:off + 3] = bytes([opcode]) + new_symbols[name].to_bytes(2, 'little')

    compact_gate_source = ROOT / 'src/compact_hud_gate.asm'
    compact_gate_binary = output.with_suffix('.compact-hud-gate.bin')
    assemble(assembler, compact_gate_source, compact_gate_binary)
    compact_gate = compact_gate_binary.read_bytes()
    if rom[priority_offset] != 0xAD:
        raise ValueError('Bank-3 marker changed; compact status gate would misidentify callers')
    image.place_reserved(COMPACT_HUD_START, COMPACT_HUD_END, compact_gate)
    platform_callbacks = bytes.fromhex('a9 06 8d 00 c0 20 a3 f3 20 b6 dc 4c 69 84 a9 06 8d 00 c0 20 27 d7 a9 03 8d 00 c0 60')
    assert len(platform_callbacks) <= 0x8470 - 0x8453
    small_source = ROOT / 'src/small_platform_gates.asm'
    small_binary = output.with_suffix('.small-platform.bin')
    assemble(assembler, small_source, small_binary)
    gate = small_binary.read_bytes()
    if len(gate) > 0xFDDB - 0xFDC0:
        raise ValueError('Small platform gate exceeds fixed-bank padding')
    image.replace_native(7, 0xFDC0, b'\xff' * len(gate), gate)
    platform_callbacks_offset = 16 + 4 * 8192 + 0x453
    rom[platform_callbacks_offset:platform_callbacks_offset + len(platform_callbacks)] = platform_callbacks
    hud_source = ROOT / 'src/player_logic_geometry_gate.asm'
    hud_binary = output.with_suffix('.hud-attributes.bin')
    assemble(assembler, hud_source, hud_binary)
    hud = hud_binary.read_bytes()
    if len(hud) != 0x8485 - 0x8470:
        raise ValueError('HUD attribute helper must fill its reservation')
    hud_offset = 16 + 4 * 8192 + 0x470
    rom[hud_offset:hud_offset + len(hud)] = hud
    from resident_player_boxes import SELECTOR, WRITER, writer_assembly
    writer_source = output.with_suffix('.resident-player-boxes.asm')
    writer_binary = output.with_suffix('.resident-player-boxes.bin')
    writer_source.write_text(writer_assembly())
    assemble(assembler, writer_source, writer_binary)
    writer = writer_binary.read_bytes()
    image.replace_native(1, WRITER, b'\xff' * len(writer), writer)
    image.replace_native(1, 0xDA6C, bytes.fromhex('20 1a e5'), b'\x20' + WRITER.to_bytes(2, 'little'))
    image.replace_native(4, 0x8482, bytes.fromhex('4c 1a e5'), b'\x4c' + WRITER.to_bytes(2, 'little'))
    active_box = bytes.fromhex('a6 ee bd') + SELECTOR.to_bytes(2, 'little') + b'\xaa'
    image.place_reserved(*BACKGROUND_BOX_ACTOR, active_box)
    image.place_reserved(*ENEMY_BOX_ACTOR, active_box)
    bubble_gate = bytes.fromhex('a9 02 8d 00 c0 20 00 cc 4c') + new_symbols['RestoreNativeBank'].to_bytes(2, 'little')
    bubble_entry = symbols(bubble_listing)['BubblePass'].to_bytes(2, 'little')
    bubble_gate = bytes.fromhex('a9 02 8d 00 c0 20') + bubble_entry + bytes.fromhex('4c b1 8d')
    if len(bubble_gate) != 0x8490 - 0x8485:
        raise ValueError('Bubble gate must fill its reservation')
    rom[16 + 4 * 8192 + 0x485:16 + 4 * 8192 + 0x485 + len(bubble_gate)] = bubble_gate
    dispatch = bytes.fromhex('4c 85 84').ljust(BUBBLE_DISPATCH_END - BUBBLE_DISPATCH_START, b'\xea')
    image.place_reserved(BUBBLE_DISPATCH_START, BUBBLE_DISPATCH_END, dispatch)
    image.place_reserved(*SHOT_STATE_BRANCHES, bytes.fromhex('f0 e7 88 f0 39 d0 00'))
    firebar_source = ROOT / 'src/firebar_actor_centers.asm'
    firebar_binary = output.with_suffix('.firebar-centers.bin')
    firebar_centers_source = firebar_source.read_text()
    center_offsets_start = firebar_centers_source.index('.org $8D79')
    firebar_centers_source = '.org $8D62\n    LDA #$03\n    STA $C000\n    JSR $D900\n    LDA #$06\n    STA $C000\n    JMP $D7A4\n' + firebar_centers_source[center_offsets_start:]
    output.with_suffix('.firebar-centers.asm').write_text(f"SwapPairs = ${new_symbols['SwapPairs']:04X}\n" + firebar_centers_source)
    assemble(assembler, output.with_suffix('.firebar-centers.asm'), firebar_binary)
    firebar_centers = firebar_binary.read_bytes()
    if len(firebar_centers) != 0x8D88 - 0x8D62:
        raise ValueError('Firebar centers must fill the reserved bridge')
    rom[16 + 4 * 8192 + 0xD62:16 + 4 * 8192 + 0xD62 + len(firebar_centers)] = firebar_centers
    firebar_entry = bytes.fromhex('4c 62 8d ea ea ea')
    image.place_reserved(FIREBAR_DISPATCH_START, FIREBAR_DISPATCH_END, firebar_entry + b'\xea' * 10)
    image.replace_native(7, 0xFDD5, b'\xff' * 4, bytes.fromhex('73 73 5b 5b'))
    image.replace_native(6, 0xCE1D, b'\xea' * 10, bytes.fromhex('ac 6f 07 b9 d5 fd 9d 02 03 60'))
    image.replace_native(4, 0x84C2, bytes.fromhex('a9 73 9d 02 03'), bytes.fromhex('20 1d ce ea ea'))
    image.place_reserved(
        *FIREBAR_EXTRA_TAIL,
        b'\x4c' + new_symbols['FirebarExtraTail'].to_bytes(2, 'little') + b'\xea',
    )
    native_hazard = ROOT / 'src/fast_native_firebars.asm'
    native_hazard_binary = output.with_suffix('.native-firebars.bin')
    assemble(assembler, native_hazard, native_hazard_binary)
    code = native_hazard_binary.read_bytes()
    size = 0xCF30 - 0xCEEF
    offset = 16 + 6 * 8192 + 0xCEEF - 0xC000
    if len(code) > size:
        raise ValueError('Native firebar sample loop exceeds its reservation')
    rom[offset:offset + size] = code.ljust(size, b'\xea')
    lifetime_source = ROOT / 'src/enemy_lifetime.asm'
    lifetime_binary = output.with_suffix('.enemy-lifetime.bin')
    assemble(assembler, lifetime_source, lifetime_binary)
    lifetime = lifetime_binary.read_bytes()
    image.place_reserved(*VISIBLE_ENEMY_GATE, lifetime)
    image.replace_native(6, 0xC962, bytes.fromhex('4c 9e d7'), bytes.fromhex('4c 26 cf'))
    hazard_source = ROOT / 'src/shared_hazards.asm'
    hazard_generated = output.with_suffix('.hazards.asm')
    hazard_config = f'RESIDENT_FIREBAR_INJURY = {1}\nApplyExtraInjury = $8D79\nCACHED_FIREBAR_WINDOWS = {1}\nFAST_FIREBAR_CULL = {1}\n'
    window_symbols = 'FirebarNativeBias = $6280\nFirebarExtraY = $6282\nFirebarExtraWidth = $6284\nFirebarExtraCenter = $6286\nFirebarExtraBias = $6288\nFirebarHitMask = $628E\nFirebarR = $628F\nFirebarSpanX = $6290\nFirebarSafeY = $6291\nFirebarSpanYBase = $6292\nFirebarOamY = $6293\nFirebarOamStep = $6294\nFirebarTmpSpan = $6295\n'
    hazard_config += window_symbols
    windows_source = ROOT / 'src/firebar_windows.asm'
    windows_generated = output.with_suffix('.firebar-windows.asm')
    windows_binary = output.with_suffix('.firebar-windows.bin')
    windows_generated.write_text(f'FAST_FIREBAR_CULL = {1}\nMODULAR_FIREBAR_SPAN = {1}\nFIREBAR_EXT_ONLY = 0\n' + window_symbols + windows_source.read_text())
    assemble(assembler, windows_generated, windows_binary)
    code = windows_binary.read_bytes()
    offset = priority_offset + 0x16F0
    if len(code) > 0x1800 - 0x16F0 or rom[offset:offset + len(code)] != b'\xff' * len(code):
        raise ValueError(f'Firebar windows ({len(code)}B) overlap adjacent bank-3 code')
    rom[offset:offset + len(code)] = code
    ext_generated = output.with_suffix('.firebar-windows-ext.asm')
    ext_binary = output.with_suffix('.firebar-windows-ext.bin')
    ext_generated.write_text('FAST_FIREBAR_CULL = 1\nMODULAR_FIREBAR_SPAN = 0\nFIREBAR_EXT_ONLY = 1\n' + window_symbols + windows_source.read_text())
    assemble(assembler, ext_generated, ext_binary)
    ext_code = ext_binary.read_bytes()
    ext_off = priority_offset + 0x4E2
    if len(ext_code) > 0x600 - 0x4E2 or rom[ext_off:ext_off + len(ext_code)] != b'\x00' * len(ext_code):
        raise ValueError(f'Firebar extra windows ({len(ext_code)}B) overlap priority code')
    rom[ext_off:ext_off + len(ext_code)] = ext_code
    image.place_reserved(*FIREBAR_PALETTE_GATE, bytes.fromhex('20 50 84 4c 69 84'))
    hazard_config += 'ExtraFirebarPaletteGate = $8D3D\n'
    hazard_body = hazard_source.read_text()
    from firebar_tables import assembly as firebar_tables_assembly, draw_only_seg_assembly, segment_dispatch
    fused_source = ROOT / 'src/fused_firebars.asm'
    fused_body = fused_source.read_text()
    start = fused_body.index('    LDY #$04\n', fused_body.index('RunFusedFirebar:'))
    end = fused_body.index('\nDrawFirebarSegment:', start)
    tail = fused_body.index('\nFirebarRadiusIndex:', end)
    fused_body = fused_body[:start] + segment_dispatch(direct_emit=True) + fused_body[end:tail] + '\n'
    prefix = draw_only_seg_assembly()
    hazard_body = f"FirebarNativeInjury = ${new_symbols['FirebarNativeInjury']:04X}\nSIGNED_FIREBAR_AMPLITUDES = {1}\n" + prefix + fused_body + '\n' + hazard_body.replace('.org $D900\n', '', 1) + '\n' + firebar_tables_assembly(rom, True, draw_only=True)
    hazard_generated.write_text(hazard_config + hazard_body + '\n.org $DF00\n' + classifier_source.read_text())
    hazard_binary = output.with_suffix('.hazards.bin')
    assemble(assembler, hazard_generated, hazard_binary, output.with_suffix('.hazards.lst'))
    hazards = hazard_binary.read_bytes()
    hazard_base = 0x18B2
    if len(hazards) > 0x2000 - hazard_base:
        raise ValueError('Shared hazards exceed bank3')
    if hazard_base < 0x1900 and rom[priority_offset + hazard_base:priority_offset + 0x1900] != b'\xff' * (0x1900 - hazard_base):
        raise ValueError('Firebar draw-only helper overlaps platform contacts')
    rom[priority_offset + hazard_base:priority_offset + hazard_base + len(hazards)] = hazards
    demo_source = ROOT / 'src/title_demo.asm'
    demo_generated = output.with_suffix('.title-demo.asm')
    demo_binary = output.with_suffix('.title-demo.bin')
    tables = []
    for label, address in (('SoloDemoButtons', 0x833F), ('SoloDemoTimes', 0x8354)):
        start = address - 0x8000
        tables.append(label + ':\n.db ' + ','.join((f'${byte:02X}' for byte in cartridge.prg[start:start + 23])))
    demo_generated.write_text(demo_source.read_text() + '\n' + '\n'.join(tables) + '\n')
    assemble(assembler, demo_generated, demo_binary)
    demo = demo_binary.read_bytes()
    image.replace_native(3, 0xD600, b'\xff' * len(demo), demo)
    gate = bytes.fromhex('a9 03 8d 00 c0 20 00 d6 48 a9 06 8d 00 c0 68 60')
    image.place_reserved(DEMO_WORKER_START, DEMO_CLEAR_START, gate)
    image.replace_native(
        4,
        0x8450,
        bytes.fromhex('ae 00 03'),
        b'\x4c' + new_symbols['NativePlayerPaletteGate'].to_bytes(2, 'little'),
    )
    image.place_reserved(DEMO_CLEAR_START, DEMO_SPRING_START, bytes.fromhex('20 ae 8e c8 20 c0 fe a9 00 88 60'))
    for address in DEMO_CLEAR_CALLS:
        image.place_reserved(address, address + 3, b'\x20' + DEMO_CLEAR_START.to_bytes(2, 'little'))
    image.place_reserved(DEMO_SPRING_START, DEMO_SPRING_END, bytes.fromhex('c9 32 d0 03 20 76 b8 18 60'))
    springs_source = ROOT / 'src/resident_springs.asm'
    springs_binary = output.with_suffix('.resident-springs.bin')
    springs_listing = output.with_suffix('.resident-springs.lst')
    assemble(assembler, springs_source, springs_binary, springs_listing)
    springs_worker = springs_binary.read_bytes()
    image.place_reserved(SPRING_WORKER_START, SPRING_WORKER_END, springs_worker)
    spring_entries = symbols(springs_listing)
    for address, name in SPRING_CALLS:
        image.place_reserved(address, address + 3, b'\x20' + spring_entries[name].to_bytes(2, 'little'))
    image.replace_native(
        7,
        0xFEF3,
        bytes.fromhex('20 00 80'),
        b'\x20' + new_symbols['RestoreSpritePriority'].to_bytes(2, 'little'),
    )
    image.replace_native(
        7,
        0xFF1A,
        bytes.fromhex('8d 4d 07'),
        b'\x20' + new_symbols['PrepareSpritePriority'].to_bytes(2, 'little'),
    )
    image.replace_native(
        7,
        0xFE53,
        bytes.fromhex('a9 02 8d 14 40'),
        b'\x4c' + PRIORITY_DMA.to_bytes(2, 'little') + b'\xea\xea',
    )
    image.replace_native(
        6,
        0xC941,
        bytes.fromhex('4c 88 ea'),
        b'\x4c' + new_symbols['FastEnemyGraphicsGate'].to_bytes(2, 'little'),
    )
    image.replace_native(
        5,
        0xBCB1,
        bytes.fromhex('20 db e8'),
        b'\x20' + new_symbols['PowerupGraphicsGate'].to_bytes(2, 'little'),
    )
    image.replace_native(5, 0xBBF3, bytes.fromhex('a6 ee bc c5 bb'), bytes.fromhex('4c a9 8d ea ea'))
    for address in (0xC93E, 0xC949):
        image.replace_native(
            6,
            address,
            bytes.fromhex('20 a3 f3'),
            b'\x20' + new_symbols['FastEnemyRelativeGate'].to_bytes(2, 'little'),
        )
    chr_branch = new_symbols['UpdateCHR_And_PPU'] + 10
    chr_offset = 16 + 7 * 8192 + chr_branch - 0xE000
    if rom[chr_offset] != 0xD0:
        raise ValueError('Unexpected CHR mode branch')
    rom[chr_offset:chr_offset + 2] = bytes.fromhex('90 00')
    image.replace_native(
        4,
        0x820F,
        bytes.fromhex('20 e3 81'),
        b'\x20' + new_symbols['VictoryWalkLastActor'].to_bytes(2, 'little'),
    )
    image.place_reserved(*ATTRACT_DRAW, b'\x20' + new_symbols['FastDrawPair'].to_bytes(2, 'little'))
    image.place_reserved(*PAIR_DRAW_ENTRY, bytes.fromhex('bc c8 01 bd 5a 07 30 e7 86 ee 20 00 da'))
    image.place_reserved(*BRICK_RESPONSE, bytes.fromhex('b4 e5 f0 02 a9 00 90 28'))
    image.replace_native(
        7,
        0xFFC1,
        bytes.fromhex('8d 11 40'),
        b'\x20' + new_symbols['ColdBootDisplayInit'].to_bytes(2, 'little'),
    )
    state_source = 'a0 00'
    new = bytes.fromhex(f'a6 ee b5 e5 c9 02 b0 f7 f6 e5 b5 e5 0a 75 e5 69 06 {state_source} 4c a3 da')
    image.place_reserved(
        POWERUP_PICKUP_START,
        POWERUP_PICKUP_END,
        new.ljust(POWERUP_PICKUP_END - POWERUP_PICKUP_START, b'\xea'),
    )
    powerup_ready_source = ROOT / 'src/powerup_ready.asm'
    ready_generated = output.with_suffix('.powerup-ready.asm')
    ready_generated.write_text(f'EXTRA_SPRING_CONTACTS = {1}\n' + powerup_ready_source.read_text())
    powerup_ready_binary = output.with_suffix('.powerup-ready.bin')
    assemble(assembler, ready_generated, powerup_ready_binary)
    ready = powerup_ready_binary.read_bytes()
    if len(ready) > 0xD96D - 0xD95D:
        raise ValueError('Powerup emergence guard overlaps 1UP')
    image.replace_native(6, 0xD95D, b'\xea' * len(ready), ready)
    fire_call = b'\x20' + new_symbols['FirePlayerAttributes'].to_bytes(2, 'little') + bytes.fromhex('4c 33 f2') + b'\xea' * 12
    image.place_reserved(*FIRE_PALETTE_ENTRY, fire_call)
    coin_gate = bytes.fromhex('48 a9 02 8d 00 c0 4c 00 cb ea ea')
    image.replace_native(7, 0xF227, b'\xea' * len(coin_gate), coin_gate)
    image.replace_native(4, 0x8A73, bytes.fromhex('20 a8 8a'), bytes.fromhex('20 27 f2'))
    image.replace_native(
        7,
        0xF239,
        bytes.fromhex('bd fb ef 85 00 bd fc ef 20 aa f4'),
        b'\x4c' + new_symbols['DrawPlayerRow'].to_bytes(2, 'little') + b'\xea' * 8,
    )
    image.replace_native(7, 0xF23C, b'\xea' * 8, bytes.fromhex('b5 c5 9d 68 62 4c 89 d7'))
    image.place_reserved(*PLATFORM_CAPTURE_CALL, bytes.fromhex('20 3c f2'))
    enemy_row_tail = bytes.fromhex('4c 59 ec') + b'\xea' * 3
    image.replace_native(
        7,
        0xEC50,
        bytes.fromhex('20 a2 f4 20 a2 f4 20 a2 f4'),
        b'\x20' + new_symbols['FastEnemyRowsGate'].to_bytes(2, 'little') + enemy_row_tail,
    )
    image.replace_native(
        6,
        0xC94C,
        bytes.fromhex('20 88 ea'),
        b'\x20' + new_symbols['FastEnemyGraphicsGate'].to_bytes(2, 'little'),
    )
    image.replace_native(
        6,
        0xC94F,
        bytes.fromhex('20 ba e4'),
        b'\x20' + new_symbols['EnemyBoundsGate'].to_bytes(2, 'little'),
    )
    image.place_reserved(*PLAYER_PALETTE_CALL, b'\x20' + new_symbols['PlayerAttributeHook'].to_bytes(2, 'little'))
    image.place_reserved(*PLAYER_CLIP_GATE, b'\x4c' + side_symbols['FastPlayerClip'].to_bytes(2, 'little'))
    image.place_reserved(*SHOT_ENEMY_GATE, b'\x20' + new_symbols['FastFireballEnemyCollision'].to_bytes(2, 'little'))
    fireball_loop_source = ROOT / 'src/fireball_enemy_loop.asm'
    fireball_loop_binary = output.with_suffix('.fireball-enemy-loop.bin')
    assemble(assembler, fireball_loop_source, fireball_loop_binary)
    fireball_loop = fireball_loop_binary.read_bytes()
    begin, end = (0xD7FA, 0xD855)
    if len(fireball_loop) > end - begin:
        raise ValueError('Projectile enemy loop overlaps native hit tables')
    loop_offset = 16 + 6 * 8192 + begin - 0xC000
    rom[loop_offset:loop_offset + end - begin] = fireball_loop.ljust(end - begin, b'\xea')
    step_start, step_end = (0xB5DC, 0xB5FD)
    step_offset = 16 + 5 * 8192 + step_start - 0xA000
    step = bytes.fromhex('a9 02 8d 00 c0 20 00 da a9 06 8d 00 c0')
    step += bytes.fromhex('a6 0b')
    for name in ('FastFireballGeometry', 'FastFireballBackground'):
        step += b'\x20' + new_symbols[name].to_bytes(2, 'little')
    step += bytes.fromhex('4c fd b5')
    if len(step) > step_end - step_start:
        raise ValueError('Projectile motion overlaps native offscreen test')
    rom[step_offset:step_offset + step_end - step_start] = step.ljust(step_end - step_start, b'\xea')
    wram_terrain_base = 0x6E00
    terrain_call = b'\x20' + wram_terrain_base.to_bytes(2, 'little')
    leash = new_symbols['CheckLeashAndScroll'].to_bytes(2, 'little')
    image.place_reserved(
        *ATTRACT_CAMERA,
        bytes.fromhex('90 05 ad 6f 07 d0 0f ad 6f 07 d0 48 20 77 b5 c9 50 90 41 4c 09 ae 20') + leash + bytes.fromhex('90 39'),
    )
    image.replace_native(5, 0xB577, b'\xea' * 16, bytes.fromhex('a5 e2 f0 08 b0 03 a9 00 60 4c c1 af ad 55 07 60'))
    image.place_reserved(*ACTOR_TERRAIN_GATE, terrain_call + bytes.fromhex('4c c9 af a5 8b ed 1c 07 60 ea ea'))
    image.replace_native(
        5,
        0xBE2F,
        bytes.fromhex('a0 0d d9 21 be f0 04 88 10 f8 18 60'),
        b'\x4c' + new_symbols['FastBrickClassifier'].to_bytes(2, 'little') + b'\xea' * 9,
    )
    image.replace_native(
        6,
        0xDEE4,
        bytes.fromhex('20 4c e6'),
        b'\x20' + new_symbols['CachedSecondFootProbe'].to_bytes(2, 'little'),
    )
    tally_dispatch = bytes.fromhex('a9 02 8d 00 c0 20 00 db a9 06 8d 00 c0 4c ee bb')
    image.place_reserved(
        COIN_TALLY_START,
        COIN_TALLY_END,
        tally_dispatch.ljust(COIN_TALLY_END - COIN_TALLY_START, b'\xea'),
    )
    image.replace_native(6, 0xDF8A, bytes.fromhex('20 50 e6'), bytes.fromhex('20 57 e6'))
    horizontal_source = ROOT / 'src/horizontal_motion.asm'
    horizontal_generated = output.with_suffix('.horizontal.asm')
    horizontal_binary = output.with_suffix('.horizontal.bin')
    horizontal_generated.write_text('HORIZONTAL_ENTRY = $BF3D\nHORIZONTAL_FRACTION = $0400\nEXTRA_HORIZONTAL_FRACTION = 0\n' + horizontal_source.read_text())
    assemble(assembler, horizontal_generated, horizontal_binary)
    image.place_reserved(HORIZONTAL_MOTION_START, HORIZONTAL_MOTION_END, horizontal_binary.read_bytes())
    extra_generated = output.with_suffix('.resident-horizontal.asm')
    extra_binary = output.with_suffix('.resident-horizontal.bin')
    extra_generated.write_text('HORIZONTAL_ENTRY = $CE67\nHORIZONTAL_FRACTION = $620A\nEXTRA_HORIZONTAL_FRACTION = 1\n' + horizontal_source.read_text())
    assemble(assembler, extra_generated, extra_binary)
    extra_motion = extra_binary.read_bytes()
    if len(extra_motion) != 0xCEB3 - 0xCE67:
        raise ValueError('Resident horizontal motion must fill its reservation')
    offset = 16 + 6 * 8192 + 0xCE67 - 0xC000
    rom[offset:offset + len(extra_motion)] = extra_motion
    for address in (0xB243, 0xB298):
        image.replace_native(5, address, bytes.fromhex('20 38 bf'), bytes.fromhex('20 67 ce'))
    vertical_source = ROOT / 'src/resident_vertical_position.asm'
    vertical_binary = output.with_suffix('.resident-vertical.bin')
    vertical_listing = output.with_suffix('.resident-vertical.lst')
    assemble(assembler, vertical_source, vertical_binary, vertical_listing)
    vertical = vertical_binary.read_bytes()
    vertical_entries = symbols(vertical_listing)
    offset = 16 + 6 * 8192 + 0xEB3
    free_end = 16 + 6 * 8192 + 0xF26
    fused_entry = 16 + 6 * 8192 + 0xE17
    if rom[fused_entry:fused_entry + 3] != bytes.fromhex('4c 62 8d') or not 0xCEEF - 0xCEB3 <= len(vertical) <= free_end - offset:
        raise ValueError('Unexpected native firebar or resident movement layout')
    rom[offset:offset + len(vertical)] = vertical
    for start, end, entry in VERTICAL_ENTRY_SITES:
        jump = b'\x4c' + vertical_entries[entry].to_bytes(2, 'little')
        image.place_reserved(start, end, jump.ljust(end - start, b'\xea'))
    image.place_reserved(
        AXE_BRIDGE_START,
        AXE_BRIDGE_END,
        bytes.fromhex('4c 31 e0 a9 06 8d 00 c0 20 b2 bf a9 03 8d 00 c0 60'),
    )
    input_state_src = output.with_suffix('.controller-state.asm')
    input_state_bin = output.with_suffix('.controller-state.bin')
    input_state_src.write_text(controller_publication(0x8E3E, '$8EA4'))
    assemble(assembler, input_state_src, input_state_bin)
    input_state = input_state_bin.read_bytes()
    if len(input_state) != 0x8EA4 - 0x8E3E:
        raise ValueError('Controller publication exceeds its bank-0 reservation')
    input_offset = 16 + 0x8E3E - 0x8000
    rom[input_offset:input_offset + len(input_state)] = input_state
    image.replace_native(0, 0x8EB9, bytes.fromhex('0d 06 61 0d 07 61'), bytes.fromhex('0d c0 01 0d c1 01'))
    image.replace_native(
        0,
        0x8D23,
        bytes.fromhex('4c 00 8e'),
        b'\x4c' + frame_symbols['FastReadFourScore'].to_bytes(2, 'little'),
    )
    image.replace_native(
        7,
        0xFE92,
        bytes.fromhex('a9 02 8d 00 80 ad 6b 07 4a b0 23 a5 df'),
        b'\x20' + frame_symbols['FastNMIPrefix'].to_bytes(2, 'little') + bytes.fromhex('a9 02 8d 00 80 90 57 4c 1d ff'),
    )
    gate_source = ROOT / 'src/empty_enemy_gate.asm'
    gate_binary = output.with_suffix('.enemy-gate.bin')
    gate_generated = output.with_suffix('.enemy-gate.asm')
    gate_generated.write_text(f'EARLY_ENEMY_BATCH_REJECTION = {1}\nBATCH_ENEMY_TAIL = {1}\n' + gate_source.read_text())
    assemble(assembler, gate_generated, gate_binary)
    gate = gate_binary.read_bytes()
    if len(gate) > 0xFEC0 - 0xFEA0:
        raise ValueError('Empty-enemy gate exceeds relocated timer area')
    gate_offset = 16 + 7 * 8192 + 0x1EA0
    rom[gate_offset:gate_offset + 0xFEC0 - 0xFEA0] = gate + b'\xff' * (0xFEC0 - 0xFEA0 - len(gate))
    image.place_reserved(*FRAME_EMPTY_ENEMY_GATE, bytes.fromhex('20 a0 fe'))
    oam_gates = bytearray()
    for label in ['FastClearOAMUp', 'FastClearOAMDown']:
        oam_gates += bytes.fromhex('a9 01 8d 00 c0 20') + oam_symbols[label].to_bytes(2, 'little') + bytes.fromhex('a9 06 8d 00 c0 60')
    if len(oam_gates) != 0xFEDC - 0xFEC0:
        raise ValueError('OAM gates must fill relocated random shift area')
    oam_gate_offset = 16 + 7 * 8192 + 0x1EC0
    rom[oam_gate_offset:oam_gate_offset + len(oam_gates)] = oam_gates
    score_gate = bytes.fromhex('a9 01 8d 00 c0 20') + score_symbols['FastScoreDigits'].to_bytes(2, 'little') + bytes.fromhex('a9 06 8d 00 c0 a9 00 a2 ff 60')
    score_gate_offset = 16 + 7 * 8192 + 0x1EDC
    if len(score_gate) != 0xFEEE - 0xFEDC:
        raise ValueError('Score gate must fill its reservation')
    rom[score_gate_offset:score_gate_offset + len(score_gate)] = score_gate
    image.place_reserved(*SCORE_DIGIT_GATE, bytes.fromhex('4c dc fe ea'))
    image.replace_native(4, 0x8CF6, bytes.fromhex('c8 b1 00'), bytes.fromhex('4c 8c 8d'))
    image.replace_native(7, 0xFF00, bytes.fromhex('20 26 80'), bytes.fromhex('20 ce fe'))
    image.replace_native(7, 0xFFF2, b'\xff' * 8, bytes.fromhex('a9 02 8d 00 c0 4c 00 c9'))
    recycle_source = ROOT / 'src/oam_recycle.asm'
    recycle_binary = output.with_suffix('.oam-recycle.bin')
    assemble(assembler, recycle_source, recycle_binary)
    recycle = recycle_binary.read_bytes()
    if len(recycle) != 0x80A7 - 0x8017 or any(recycle[0x17:0x85]):
        raise ValueError('OAM recycler overlaps native mode code')
    image.place_reserved(0x8017, 0x802E, recycle[:0x17])
    image.place_reserved(0x809C, 0x80A7, recycle[0x85:])
    image.place_reserved(0x83BA, 0x83BE, bytes.fromhex('4c 9c 80 ea'))
    image.place_reserved(0x83CB, 0x83CF, bytes.fromhex('4c 17 80 ea'))
    image.place_reserved(0x83AB, 0x83B0, bytes.fromhex('2c 40 62 50 0e'))
    image.replace_native(7, 0xFEF9, bytes.fromhex('ad dc 06 10 07'), bytes.fromhex('2c 40 62 70 07'))
    image.replace_native(7, 0xFEFE, bytes.fromhex('a9 f8 20 ce fe 90 06'), bytes.fromhex('20 ce fe 90 08 ea ea'))
    image.replace_native(7, 0xFF08, bytes.fromhex('20 17 80'), bytes.fromhex('20 c0 fe'))
    if bytes(rom[16 + 7 * 8192 + 0x494:16 + 7 * 8192 + 0x498]) != bytes([0, 0, 8, 8]):
        raise ValueError('Unexpected native projectile hitbox')
    image.place_reserved(
        *OFFSCREEN_GATE,
        b'\x4c' + new_symbols['FastOffscreenBits'].to_bytes(2, 'little') + b'\xea' * 2,
    )
    image.place_reserved(*BACKGROUND_PROBE_GATE, b'\x4c' + new_symbols['FastBlockProbe'].to_bytes(2, 'little'))
    if bytes(rom[16 + 4 * 8192 + 0x19B3:16 + 4 * 8192 + 0x19B7]) != bytes([0, 0xD0, 5, 5]):
        raise ValueError('Unexpected collision-buffer page bases')


def link_graphics_and_collision(image: CartridgeImage, output: Path, assembler: str,
                                new_symbols: dict[str, int]) -> None:
    from chr_layout import LAYOUTS

    rom = image.data
    chr_placements = LAYOUTS
    bank_offset = 16 + 8192
    listing = output.with_suffix('.engine.lst')
    bubble_listing = output.with_suffix('.bubble.lst')
    rf_syms = symbols(output.with_suffix('.resident-fireballs.lst'))
    from character_graphics import install
    from chr_layout import compile_layouts
    chr_source = output.with_suffix('.chr-layout.asm')
    chr_listing = output.with_suffix('.chr-layout.lst')
    layout_code, _ = compile_layouts(
        rom,
        retain_layout=True,
        layouts=chr_placements,
        fast_dispatch=True,
        resident_usage=True,
    )
    pose_offset = 16 + 7 * 8192 + 0xFFB
    native_tiles = set(rom[pose_offset:pose_offset + 0xD4])
    for _, _, _, destinations in chr_placements:
        if any((native_tiles.intersection(range(first, first + 8)) for first in destinations)):
            raise ValueError('A CHR layout overlaps native player graphics')
    chr_source.write_text(layout_code)
    chr_binary = output.with_suffix('.chr-layout.bin')
    assemble(assembler, chr_source, chr_binary, chr_listing)
    chr_code = chr_binary.read_bytes()
    off = 16 + 3 * 8192 + 0xC00
    if len(chr_code) > 0x800 or any((byte != 0xff for byte in rom[off:off + len(chr_code)])):
        raise ValueError('CHR layout resolver overlaps bank-3 routines')
    rom[off:off + len(chr_code)] = chr_code
    death_source = ROOT / 'src/player_death_batch.asm'
    death_binary = output.with_suffix('.player-death.bin')
    death_generated = output.with_suffix('.player-death.asm')
    death_generated.write_text(f'NATIVE_DEATH_TRANSITION = {1}\nPRESERVE_SOLO_GAME_OVER = {1}\nSETTLE_PENDING_REWARDS = {1}\nQUEUE_RECOVERED_LIFE_SOUND = {1}\n' + death_source.read_text())
    assemble(assembler, death_generated, death_binary)
    death_code = death_binary.read_bytes()
    death_offset = 16 + 3 * 8192 + 0x1500
    if len(death_code) > 0x100 or any((byte != 0xff for byte in rom[death_offset:death_offset + len(death_code)])):
        raise ValueError('Death recorder overlaps bank-3 routines')
    rom[death_offset:death_offset + len(death_code)] = death_code
    image.place_reserved(*PAIR_HUD_STORES, bytes.fromhex('a8 b0 02 60 a8 b1 02 68 b0 b2 02 60 b0 b3 02 68'))
    column_relocation = []
    sites = [
        (4, 0x88C9, 0xAC, 0x354),
        (4, 0x88D1, 0x99, 0x356),
        (4, 0x88D7, 0x99, 0x355),
        (4, 0x88DC, 0x99, 0x357),
        (4, 0x8912, 0x9D, 0x358),
        (4, 0x8918, 0x9D, 0x359),
        (4, 0x895F, 0x99, 0x355),
        (4, 0x8962, 0x8C, 0x354),
        (4, 0x89A5, 0xAC, 0x354),
        (4, 0x89AA, 0x99, 0x355),
        (4, 0x89B2, 0x99, 0x356),
        (4, 0x89BA, 0x99, 0x358),
        (4, 0x89BF, 0x99, 0x357),
        (4, 0x89CF, 0x99, 0x355),
        (4, 0x89D2, 0x8C, 0x354),
        (4, 0x8A64, 0xAD, 0x355),
        (5, 0xAD69, 0x8D, 0x354),
    ]
    for bank, pc, opcode, old in sites:
        new = 0x6100 + old - 0x354
        image.replace_native(
            bank,
            pc,
            bytes([opcode]) + old.to_bytes(2, 'little'),
            bytes([opcode]) + new.to_bytes(2, 'little'),
        )
        column_relocation.append({'bank': bank, 'pc': f'{pc:04X}', 'old': f'{old:04X}', 'new': f'{new:04X}'})
    for index in (6, 7):
        image.replace_native(7, 0xFDF5 + index, b'U', b'\x01')
        image.replace_native(7, 0xFE08 + index, b'\x03', b'a')
    image.replace_native(7, 0xFE80, bytes.fromhex('9d 00 03 9d 01 03'), bytes.fromhex('20 40 e4 ea ea ea'))
    clear_source = ROOT / 'src/clear_vram_buffers.asm'
    clear_binary = output.with_suffix('.clear-vram.bin')
    assemble(assembler, clear_source, clear_binary)
    clear = clear_binary.read_bytes()
    if len(clear) > 0x38:
        raise ValueError('VRAM clear exceeds reclaimed fireball body')
    prg = rom[16:16 + 65536]
    if any((prg[i] in (0x20, 0x4C) and 0xE440 <= int.from_bytes(prg[i + 1:i + 3], 'little') < 0xE478 for i in range(len(prg) - 3) if i != 7 * 8192 + 0x1E80)):
        raise ValueError('Native fireball-terrain body still has a caller')
    clear_offset = 16 + 7 * 8192 + 0x440
    rom[clear_offset:clear_offset + len(clear)] = clear
    clip_source = ROOT / 'src/clip_powerup.asm'
    clip_binary = output.with_suffix('.clip-powerup.bin')
    assemble(assembler, clip_source, clip_binary)
    clip = clip_binary.read_bytes()
    if output.with_suffix('.enemy-rows.bin').stat().st_size > 0x159 or len(clip) > 0xD900 - 0xD859:
        raise ValueError('Powerup clip overlaps adjacent rendering code')
    rom[bank_offset + 0x1859:bank_offset + 0x1859 + len(clip)] = clip
    clip_gate = bytes.fromhex('ad d2 03 29 2c d0 03 4c 64 ed a9 01 8d 00 c0 20 59 d8 48 a9 06 8d 00 c0 68 4c 86 ed')
    if len(clear) != 0x15 or len(clear) + len(clip_gate) != 0xE471 - 0xE440:
        raise ValueError('VRAM clear and powerup clip must fill their shared reservation')
    rom[clear_offset + 0x15:clear_offset + 0x15 + len(clip_gate)] = clip_gate
    image.replace_native(7, 0xE946, bytes.fromhex('4c 64 ed'), bytes.fromhex('4c 55 e4'))
    image.replace_native(7, 0xFF90, bytes.fromhex('a9 bc'), bytes.fromhex('a9 cc'))
    image.place_reserved(*HUD_TIMING_SPRITE, bytes.fromhex('f8 ff 23 58'))
    native_ports = [0xFE2C, 0xFF22, 0xFF5A, 0xFF6D, 0xFF71, 0xFF7D, 0xFF81]
    sites = [(address, 16 + 7 * 8192 + address - 0xE000) for address in native_ports]
    for line in listing.read_text().splitlines():
        m = re.match(
            '^([0-9A-Fa-f]{5})\\s+(?:8D|8E|8C) [0-9A-Fa-f]{2} [0-9A-Fa-f]{2}\\s+ST[AXY]\\s+\\$([0-9A-Fa-f]{4})\\s*$',
            line,
        )
        if m and 0x9000 <= int(m[2], 16) <= 0xFFFF:
            address = int(m[1], 16) & 0xFFFF
            operand = int(m[2], 16)
            if operand & 3 in (1, 2):
                sites.append((address, 16 + 7 * 8192 + address - 0xE000))
    for address, off in sites:
        if rom[off] not in (0x8D, 0x8E, 0x8C):
            raise ValueError('Unexpected mapper store')
        old = int.from_bytes(rom[off + 1:off + 3], 'little')
        if old not in (0x9001, 0x9002, 0xA001, 0xA002, 0xB001, 0xB002, 0xD001, 0xD002, 0xE001, 0xE002, 0xF001, 0xF002):
            raise ValueError(f'Unexpected mapper register ${old:04X}')
        new = old & 0xFFFC | (old & 1) << 1 | (old & 2) >> 1
        rom[off + 1:off + 3] = new.to_bytes(2, 'little')
    from original_cartridge import VRC6B_HEADER
    rom[:len(VRC6B_HEADER)] = VRC6B_HEADER
    from native_shot_batch import assembly_inputs, install
    batch_scan_source = output.with_suffix('.native-batch-scan.asm')
    batch_scan_binary = output.with_suffix('.native-batch-scan.bin')
    shared_scan = None
    fast_draw_addr = rf_syms.get('FastDrawFireball')
    prefix, scan_source = assembly_inputs(
        rom,
        symbols(bubble_listing)['BubblePass'],
        True,
        new_symbols['@resident_enemy_hit'],
        dry_fast_path=False,
        table_geometry=True,
        fast_shot_scan=False,
        shared_scan=shared_scan,
        fast_draw_addr=fast_draw_addr,
        late_slot=True,
        direct_draw_tail=True,
    )
    batch_scan_source.write_text(scan_source)
    assemble(assembler, batch_scan_source, batch_scan_binary)
    install(rom, prefix + batch_scan_binary.read_bytes(), image.place_reserved, water_gate=None)
    from native_shot_batch import offset
    native_geometry_source = ROOT / 'src/native_shot_geometry.asm'
    native_geometry_asm = output.with_suffix('.native-shot-geometry.asm')
    native_geometry_bin = output.with_suffix('.native-shot-geometry.bin')
    native_geometry_asm.write_text(f"DIRECT_SHOT_FALLBACK = {0}\nNativeOldGeometry = ${new_symbols['FastFireballGeometry']:04X}\n" + native_geometry_source.read_text())
    assemble(assembler, native_geometry_asm, native_geometry_bin)
    geometry = native_geometry_bin.read_bytes()
    if len(geometry) > 0x100:
        raise ValueError('Native shot geometry exceeds bank-2 reservation')
    image.replace_native(2, 0xC800, b'\xff' * len(geometry), geometry)
    begin, end = (offset(5, 0xB5DC), offset(5, 0xB5FD))
    old_step = rom[begin:end]
    if not old_step.startswith(bytes.fromhex('a9 02 8d 00 c0 20 00 da a9 06 8d 00 c0')):
        raise ValueError('Unexpected native shot flight entry')
    direct = bytes.fromhex('a9 02 8d 00 c0 20 00 da')
    direct += bytes.fromhex('a6 0b 20 00 c8 a9 06 8d 00 c0')
    direct += b'\x20' + new_symbols['FastFireballBackground'].to_bytes(2, 'little') + bytes.fromhex('4c fd b5')
    image.replace_native(5, 0xB5DC, old_step, direct.ljust(end - begin, b'\xea'))
    overlap_source = ROOT / 'src/overlap.asm'
    overlap_binary = output.with_suffix('.overlap.bin')
    assemble(assembler, overlap_source, overlap_binary)
    overlap = overlap_binary.read_bytes().ljust(BOX_OVERLAP_END - BOX_OVERLAP_START, b'\xea')
    image.place_reserved(BOX_OVERLAP_START, BOX_OVERLAP_END, overlap)
    contact_source = ROOT / 'src/player_contact_entry.asm'
    contact_binary = output.with_suffix('.player-contact-entry.bin')
    assemble(assembler, contact_source, contact_binary)
    image.replace_native(
        6,
        0xCF0F,
        bytes.fromhex('18 69 07 c9 27 90 1a b0 36 a5 07 38 f5 c3 38 e9 11 c9 0f 90 0c b0 28'),
        contact_binary.read_bytes(),
    )
    image.place_reserved(PLAYER_CONTACT_ENTRY_START, PLAYER_CONTACT_ENTRY_END, bytes.fromhex('4c 0f cf'))
    contact_miss_source = ROOT / 'src/fast_enemy_contact.asm'
    contact_miss_binary = output.with_suffix('.fast-enemy-contact.bin')
    assemble(assembler, contact_miss_source, contact_miss_binary)
    cm_bytes = contact_miss_binary.read_bytes()
    tail = cm_bytes[:4]
    body = cm_bytes[CONTACT_MISS_START - 0xD969:]
    image.replace_native(6, 0xD969, b'\xea' * 4, tail)
    image.place_reserved(CONTACT_MISS_START, CONTACT_MISS_END, body)
