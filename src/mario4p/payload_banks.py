"""Assemble player, sprite, projectile, HUD and frame-service banks."""

from pathlib import Path

from .assembler import assemble, symbols
from .image import CartridgeImage
from .layout import (
    ENGINE_BASE,
    ENGINE_LIMIT,
)
from .paths import ROOT


def install_fixed_engine(rom: bytearray, output: Path, assembler: str) -> dict[str, int]:
    binary = output.with_suffix('.engine.bin')
    listing = output.with_suffix('.engine.lst')
    engine_source = ROOT / 'src/stage3_runtime.asm'
    assemble(assembler, engine_source, binary, listing)
    engine = binary.read_bytes()
    if len(engine) > ENGINE_LIMIT - ENGINE_BASE:
        raise ValueError('Engine exceeds reserved PRG area')
    offset = 16 + 7 * 8192 + ENGINE_BASE - 0xE000
    rom[offset:offset + ENGINE_LIMIT - ENGINE_BASE] = b'\xff' * (ENGINE_LIMIT - ENGINE_BASE)
    rom[offset:offset + len(engine)] = engine
    new_symbols = symbols(listing)
    hit_bridge = new_symbols['@resident_enemy_hit'] - ENGINE_BASE
    expected_bridge = bytes.fromhex('a9 06 8d 00 c0 20 5d d8 a9 02 8d 00 c0 60')
    if engine[hit_bridge:hit_bridge + len(expected_bridge)] != expected_bridge:
        raise ValueError('Resident projectile hit symbol does not select the emitted bank bridge')
    return new_symbols


def install_payload_banks(image: CartridgeImage, output: Path, assembler: str, new_symbols: dict[str, int]) -> None:
    rom = image.data
    from chr_layout import LAYOUTS
    chr_placements = LAYOUTS
    swap_asm = (ROOT / 'src/swap_pairs.asm').read_text()
    from fireball_context import sparse_swap_assembly, reset_assembly, fractional_motion_assembly
    generated_swap = output.with_suffix('.fireball-context.asm')
    generated_swap.write_text(sparse_swap_assembly())
    fireball_swap_source = generated_swap
    generated_player_swap = output.with_suffix('.swap.asm')
    from selective_swap import assembly as selective_swap_assembly
    selective_main, selective_helper, selective_constants = selective_swap_assembly(
        swap_asm,
        profiled=True,
        spring_contacts=True,
        pipe_entrance=True,
        resident_player_boxes=True,
        resident_io=True,
        resident_coin_tallies=True,
        resident_shot_cursors=True,
        resident_springs=True,
        resident_horizontal_fractions=True,
        resident_vertical_position=True,
        resident_previous_actions=False,
    )
    generated_player_swap.write_text(f'INDEPENDENT_FIREBALLS = {1}\n' + selective_main)
    helper_source = output.with_suffix('.swap-helper.asm')
    helper_source.write_text(selective_helper)
    helper_binary = output.with_suffix('.swap-helper.bin')
    assemble(assembler, helper_source, helper_binary)
    swap_helper = helper_binary.read_bytes()
    if len(swap_helper) > 0xCE00 - 0xCCF0:
        raise ValueError('Swap helper overlaps OAM code')
    swap_binary = output.with_suffix('.swap.bin')
    assemble(assembler, generated_player_swap, swap_binary, output.with_suffix('.swap.lst'))
    swap = swap_binary.read_bytes()
    if swap[0] != 0xA5:
        raise ValueError('Bank-1 identity byte changed; renderer mapping would be unsafe')
    bank_offset = 16 + 8192
    if rom[bank_offset:bank_offset + 8192] != b'\xff' * 8192:
        raise ValueError('PRG bank 1 is not unused')
    if len(swap) > 8192:
        raise ValueError('Fast swap exceeds PRG bank')
    swap_offset = 16 + 2 * 8192
    if rom[swap_offset:swap_offset + 8192] != b'\xff' * 8192:
        raise ValueError('PRG bank 2 is not unused')
    rom[bank_offset:bank_offset + len(swap)] = swap
    fireball_binary = output.with_suffix('.fireball-swap.bin')
    assemble(assembler, fireball_swap_source, fireball_binary)
    fireball_swap = fireball_binary.read_bytes()
    motion_source = output.with_suffix('.fb-fraction.asm')
    motion_binary = output.with_suffix('.fb-fraction.bin')
    motion_source.write_text(fractional_motion_assembly())
    assemble(assembler, motion_source, motion_binary)
    motion = motion_binary.read_bytes()
    if len(fireball_swap) > 0x900 or len(motion) > 0x200:
        raise ValueError('Fractional motion overlaps projectile exchange or coin worker')
    rom[swap_offset + 0x900:swap_offset + 0x900 + len(motion)] = motion
    reset_source = output.with_suffix('.fb-reset.asm')
    reset_source.write_text(reset_assembly(True, True, chr_placements[0][3][0], resident_player_boxes=True))
    reset_binary = output.with_suffix('.fb-reset.bin')
    assemble(assembler, reset_source, reset_binary)
    reset = reset_binary.read_bytes()
    if len(fireball_swap) > 0xD00 or len(reset) > 0x100:
        raise ValueError('Fireball context bank overlaps reset helper')
    rom[swap_offset + 0xD00:swap_offset + 0xD00 + len(reset)] = reset
    coin_source = ROOT / 'src/coin_vram.asm'
    coin_binary = output.with_suffix('.coin-vram.bin')
    assemble(assembler, coin_source, coin_binary)
    coin = coin_binary.read_bytes()
    if 0xB00 + len(coin) > 0xD00:
        raise ValueError('Coin queue helper overlaps reset')
    rom[swap_offset + 0xB00:swap_offset + 0xB00 + len(coin)] = coin
    from pair_init import assembly as pair_init_assembly
    pair_source = output.with_suffix('.pair-init.asm')
    pair_source.write_text(pair_init_assembly(True, swap_asm, resident_player_boxes=True))
    pair_binary = output.with_suffix('.pair-init.bin')
    assemble(assembler, pair_source, pair_binary)
    pair_init = pair_binary.read_bytes()
    if len(pair_init) > 0x1200:
        raise ValueError('Pair initialization exceeds reserved bank-2 region')
    pair_offset = 16 + 2 * 8192 + 0xE00
    if rom[pair_offset:pair_offset + len(pair_init)] != b'\xff' * len(pair_init):
        raise ValueError('Pair initialization region is not unused')
    rom[pair_offset:pair_offset + len(pair_init)] = pair_init
    from sprite_priority import PRIORITY_SCHEDULE, assembly as priority_assembly, column_schedule
    priority_source = output.with_suffix('.priority.asm')
    priority_source.write_text(priority_assembly(True, False, 'first-slot', True))
    priority_binary = output.with_suffix('.priority.bin')
    assemble(assembler, priority_source, priority_binary, output.with_suffix('.priority.lst'))
    priority = priority_binary.read_bytes()
    priority_offset = 16 + 3 * 8192
    if len(priority) > 8192 or rom[priority_offset:priority_offset + 8192] != b'\xff' * 8192:
        raise ValueError('Sprite priority does not fit unused bank 3')
    rom[priority_offset:priority_offset + len(priority)] = priority
    schedule_source = output.with_suffix('.priority-column.asm')
    schedule_binary = output.with_suffix('.priority-column.bin')
    schedule_source.write_text(column_schedule())
    assemble(assembler, schedule_source, schedule_binary)
    schedule = schedule_binary.read_bytes()
    schedule_start = priority_offset + PRIORITY_SCHEDULE - 0xC000
    if rom[schedule_start:schedule_start + len(schedule)] != b'\xff' * len(schedule):
        raise ValueError('Column priority scheduler overlaps bank 3')
    rom[schedule_start:schedule_start + len(schedule)] = schedule

    from immediate_scores import WRAM_SCORE_READ, assembly as immediate_score_assembly
    immediate_source = output.with_suffix('.immediate-score.asm')
    immediate_source.write_text(immediate_score_assembly(new_symbols['SwapScore'], True, True, True))
    immediate_binary = output.with_suffix('.immediate-score.bin')
    assemble(assembler, immediate_source, immediate_binary)
    immediate = immediate_binary.read_bytes()
    if symbols(output.with_suffix('.priority.lst')).get('ExchangePriorityEnd', 0xC601) > 0xC600 or len(priority) > 0x800 or len(immediate) > 0x100:
        raise ValueError('Immediate score wrapper overlaps sprite priority')
    rom[priority_offset + 0x800:priority_offset + 0x800 + len(immediate)] = immediate
    from extra_hud import assembly as extra_hud_assembly
    extra_hud_source = output.with_suffix('.extra-hud.asm')
    extra_hud_source.write_text(extra_hud_assembly())
    extra_hud_binary = output.with_suffix('.extra-hud.bin')
    assemble(assembler, extra_hud_source, extra_hud_binary)
    extra_hud = extra_hud_binary.read_bytes()
    if len(extra_hud) > 0xCB00 - 0xC900:
        raise ValueError('Extra HUD overlaps compact status-number worker')
    rom[priority_offset + 0x900:priority_offset + 0x900 + len(extra_hud)] = extra_hud
    compact_source = ROOT / 'src/compact_hud_numbers.asm'
    compact_generated = output.with_suffix('.compact-hud.asm')
    compact_listing = output.with_suffix('.compact-hud.lst')
    direct_score_read = WRAM_SCORE_READ
    compact_generated.write_text(f'RESIDENT_COIN_DIGITS = {1}\nDIRECT_SCORE_READ = ${direct_score_read:04X}\n' + compact_source.read_text())
    compact_binary = output.with_suffix('.compact-hud.bin')
    assemble(assembler, compact_generated, compact_binary, compact_listing)
    compact = compact_binary.read_bytes()
    if len(compact) > 0xD400 - 0xCB00:
        raise ValueError('Compact HUD overlaps score digits')
    rom[priority_offset + 0xB00:priority_offset + 0xB00 + len(compact)] = compact
    platform_source = ROOT / 'src/platform_contacts.asm'
    platform_binary = output.with_suffix('.platform.bin')
    platform_generated = output.with_suffix('.platform.asm')
    platform_generated.write_text(f'SMALL_PLATFORM_CONTACTS = {1}\n' + platform_source.read_text())
    assemble(assembler, platform_generated, platform_binary)
    platform = platform_binary.read_bytes()
    if len(platform) > 0x100:
        raise ValueError('Platform contact helper overlaps hazards')
    rom[priority_offset + 0x1800:priority_offset + 0x1800 + len(platform)] = platform
    from render_rows import assembly
    render_source = output.with_suffix('.render.asm')
    render_source.write_text(assembly(True, True))
    render_binary = output.with_suffix('.render.bin')
    assemble(assembler, render_source, render_binary, output.with_suffix('.render.lst'))
    render = render_binary.read_bytes()
    if len(swap) > 0x500 or len(render) > 0x900 - 0x500:
        raise ValueError('Overlapping or oversized fast-render bank')
    constants_source = output.with_suffix('.swap-constants.asm')
    entrance_source = ROOT / 'src/pipe_entrance.asm'
    selective_constants += '\n' + entrance_source.read_text()
    constants_source.write_text(selective_constants)
    constants_binary = output.with_suffix('.swap-constants.bin')
    assemble(assembler, constants_source, constants_binary)
    constants = constants_binary.read_bytes()
    if len(constants) > 0xA80 - 0x950:
        raise ValueError('Equal-field helper overlaps native air collision')
    rom[bank_offset + 0x950:bank_offset + 0x950 + len(constants)] = constants
    reward_source = ROOT / 'src/score_exchange.asm'
    reward_binary = output.with_suffix('.reward.bin')
    assemble(assembler, reward_source, reward_binary)
    reward = reward_binary.read_bytes()
    if len(reward) > 0x50:
        raise ValueError('Reward context overlaps constant-state helper')
    rom[bank_offset + 0x900:bank_offset + 0x900 + len(reward)] = reward
    air_source = ROOT / 'src/fast_air_collision.asm'
    air_binary = output.with_suffix('.air.bin')
    air_generated = output.with_suffix('.air.asm')
    air_generated.write_text(f'FAST_TERRAIN_ENVELOPE = {1}\nPLAIN_CASTLE_FLOOR = {1}\nSAME_TERRAIN_FOOT = {1}\n' + f"RestoreNativeBank = ${new_symbols['RestoreNativeBank']:04X}\nExactTerrainReturn = ${new_symbols['ExactTerrainReturn']:04X}\n" + f"ColumnNibble = ${new_symbols['ColumnNibble']:04X}\n" + air_source.read_text())
    assemble(assembler, air_generated, air_binary, output.with_suffix('.air.lst'))
    air = air_binary.read_bytes()
    if 0x500 + len(render) > 0xA80 or len(air) > 8192 - 0xA80:
        raise ValueError('Fast-air code overlaps the render bank')
    batch_source = ROOT / 'src/empty_enemy_batch.asm'
    batch_binary = output.with_suffix('.batch.bin')
    batch_generated = output.with_suffix('.batch.asm')
    batch_generated.write_text(f'EARLY_ENEMY_BATCH_REJECTION = {1}\nBATCH_ENEMY_TAIL = {1}\n' + batch_source.read_text())
    assemble(assembler, batch_generated, batch_binary, output.with_suffix('.batch.lst'))
    batch = batch_binary.read_bytes()
    if 0xA80 + len(air) > 0xC00 or len(batch) > 0x200:
        raise ValueError('Empty-enemy helper overlaps adjacent bank-1 routines')
    rom[bank_offset + 0xC00:bank_offset + 0xC00 + len(batch)] = batch
    if len(batch) > 0xF0:
        raise ValueError('Empty enemy helper overlaps plain swaps')
    rom[bank_offset + 0xCF0:bank_offset + 0xCF0 + len(swap_helper)] = swap_helper
    edge_source = ROOT / 'src/player_edge_geometry.asm'
    edge_generated = output.with_suffix('.player-edges.asm')
    edge_generated.write_text(f'FUSED_PLAYER_CLIP = {1}\n' + edge_source.read_text())
    edge_binary = output.with_suffix('.player-edges.bin')
    edge_listing = output.with_suffix('.player-edges.lst')
    assemble(assembler, edge_generated, edge_binary, edge_listing)
    edge_geometry = edge_binary.read_bytes()
    edge_symbols = symbols(edge_listing)
    first = 0xC4DF
    for start, end, limit in (
        (first, edge_symbols['PlayerClipNativeEnd'], 0xC4FD),
        (0xCA60, edge_symbols['PlayerClipTopEnd'], 0xCA80),
        (0xD800, edge_symbols['PlayerClipHorizontalEnd'], 0xD859),
    ):
        offset = bank_offset + start - 0xC000
        payload = edge_geometry[start - first:end - first]
        if end > limit or rom[offset:offset + len(payload)] != b'\xff' * len(payload):
            raise ValueError('Player clipping overlaps bank-1 code')
        rom[offset:offset + len(payload)] = payload
    edge_geometry = edge_geometry[0xCD80 - first:edge_symbols['PlayerClipVerticalEnd'] - first]
    if 0xCF0 + len(swap_helper) > 0xD80 or len(edge_geometry) > 0x80:
        raise ValueError('Player edge geometry overlaps bank-1 routines')
    rom[bank_offset + 0xD80:bank_offset + 0xD80 + len(edge_geometry)] = edge_geometry
    bubble_source = ROOT / 'src/bubble_geometry.asm'
    generated_bubble = output.with_suffix('.bubble.asm')

    def build_bubble(spawn_b_addr=0xD300):
        header = f'BATCH_BUBBLE_BANK = {1}\nFAST_BUBBLE_PASS = {1}\nFAST_BUBBLE_EDGES = {1}\nFUSED_BUBBLE_HORIZONTAL = {1}\nINLINE_BUBBLE_SPRITE = {1}\nFAST_IDLE_BUBBLES = {1}\nFUSE_ACTIVE_BUBBLES = {1}\nTHREAD_BUBBLE_PASS = {1}\nBUBBLE_MASK_TABLES = {1}\nRESIDENT_PAIRB_BUBBLES = {1}\n'
        header += f'BubbleSpawnB = ${spawn_b_addr:04X}\n'
        generated_bubble.write_text(header + bubble_source.read_text())
        assemble(assembler, generated_bubble, bubble_binary, bubble_listing)
        return bubble_binary.read_bytes()
    bubble_binary = output.with_suffix('.bubble.bin')
    bubble_listing = output.with_suffix('.bubble.lst')
    bubble = build_bubble()
    if len(bubble) > 0x100:
        raise ValueError('Bubble geometry overlaps bank-2 reset')
    rom[16 + 2 * 8192 + 0xC00:16 + 2 * 8192 + 0xC00 + len(bubble)] = bubble
    from resident_fireballs import assembly as resident_shot_assembly
    resident_source = ROOT / 'src/resident_fireballs.asm'
    resident_generated = output.with_suffix('.resident-fireballs.asm')
    resident_binary = output.with_suffix('.resident-fireballs.bin')
    resident_listing = output.with_suffix('.resident-fireballs.lst')
    bubble_syms = symbols(bubble_listing)
    resident_generated.write_text(resident_shot_assembly(
        (ROOT / 'src/stage3_runtime.asm').read_text(),
        resident_source.read_text(),
        bubble_syms['BubblePass'],
        new_symbols['ColumnNibble'],
        new_symbols['@resident_enemy_hit'],
        new_symbols['FastFireballGeometry'],
        (ROOT / 'src/fireball_enemy_loop.asm').read_text(),
        resident_shot_cursors=True,
        defer_shot_boxes=False,
        split_collision_phase=True,
        cached_enemy_scan=False,
        unrolled_enemy_scan=True,
        masked_enemy_scan=False,
        resident_previous_actions=False,
        resident_pairb=True,
        bubble_check_page=bubble_syms.get('BubblePassCheckPage'),
        fast_shot_draw=True,
        direct_draw_tail=True,
    ))
    assemble(assembler, resident_generated, resident_binary, resident_listing)
    resident_code = resident_binary.read_bytes()
    offset = 16 + 2 * 8192 + 0x1250
    if len(resident_code) > 0xDB0 or rom[offset:offset + len(resident_code)] != b'\xff' * len(resident_code):
        raise ValueError('Resident fireball pass overlaps bank-2 code')
    rom[offset:offset + len(resident_code)] = resident_code
    rf_syms = symbols(resident_listing)
    bubble = build_bubble(rf_syms['BubbleSpawnB'])
    if len(bubble) > 0x100:
        raise ValueError('Bubble geometry overlaps bank-2 reset')
    rom[16 + 2 * 8192 + 0xC00:16 + 2 * 8192 + 0xC00 + len(bubble)] = bubble
    native_box_table = 16 + 7 * 8192 + 0x1DE2
    if rom[native_box_table:native_box_table + 5] != bytes.fromhex('08 0c 10 14 18'):
        raise ValueError('Unexpected native enemy box offsets')
    from projectile_scan import assembly as generate_scan
    scan_worker = generate_scan(masked=False, fast_reject=False, late_slot=True, draw_tail=rf_syms['FastDrawFireball'])
    scan_source = output.with_suffix('.shot-scan.asm')
    scan_binary = output.with_suffix('.shot-scan.bin')
    restore = rf_syms['RestoreCursor']
    scan_source.write_text(f"ResidentEnemyHitEntry = ${new_symbols['@resident_enemy_hit']:04X}\nRestoreCursor = ${restore:04X}\nShotState = $6000\n" + scan_worker)
    scan_listing = output.with_suffix('.shot-scan.lst')
    assemble(assembler, scan_source, scan_binary, scan_listing)
    scan = scan_binary.read_bytes()
    offset = 16 + 2 * 8192 + 0x925
    if len(scan) > 0xB00 - 0x925 or rom[offset:offset + len(scan)] != b'\xff' * len(scan):
        raise ValueError(f'Cached projectile scan ({len(scan)}B) overlaps bank-2 code')
    rom[offset:offset + len(scan)] = scan
    right_edge = (1, 3, 7)
    bottom_edge = (0x10, 0x30, 0x70, 0xF0)
    horizontal = bytes((8 if x == 0 else 0 if x < 0xE8 else right_edge[(x - 0xE8) // 8] for x in range(256)))
    vertical = bytes((0 if y < 0xE0 else bottom_edge[(y - 0xE0) // 8] for y in range(256)))
    offset = 16 + 2 * 8192 + 0x1E00
    if rom[offset:offset + 512] != b'\xff' * 512:
        raise ValueError('Bubble masks overlap bank-2 code')
    rom[offset:offset + 512] = horizontal + vertical
    enemy_geometry_source = ROOT / 'src/enemy_geometry.asm'
    enemy_geometry_binary = output.with_suffix('.enemy-geometry.bin')
    enemy_geometry_generated = output.with_suffix('.enemy-geometry.asm')
    enemy_geometry_generated.write_text(f'RELATIVE_ENEMY_CLIP = {1}\n' + enemy_geometry_source.read_text())
    assemble(assembler, enemy_geometry_generated, enemy_geometry_binary)
    enemy_geometry = enemy_geometry_binary.read_bytes()
    tables = tuple(rom[16 + 7 * 8192 + 0x1443:16 + 7 * 8192 + 0x1453])
    right = bytes((tables[min(x // 8, 7)] >> 4 for x in range(256)))
    left = bytes((tables[8 + min(x // 8, 7)] >> 4 for x in range(256)))
    if len(enemy_geometry) > 0x100:
        raise ValueError('Enemy geometry exceeds its bank-2 reservation')
    for start, code in ((0x1700, enemy_geometry), (0x1800, right), (0x1900, left)):
        offset = 16 + 2 * 8192 + start
        if rom[offset:offset + len(code)] != b'\xff' * len(code):
            raise ValueError('Enemy geometry overlaps bank-2 code')
        rom[offset:offset + len(code)] = code
    from resident_fireballs import native_flight_assembly
    flight_source = output.with_suffix('.native-flight.asm')
    flight_source.write_text(native_flight_assembly((ROOT / 'src/resident_fireballs.asm').read_text()))
    flight_binary = output.with_suffix('.native-flight.bin')
    assemble(assembler, flight_source, flight_binary)
    flight = flight_binary.read_bytes()
    offset = 16 + 2 * 8192 + 0x1A00
    if len(flight) > 0x400 or rom[offset:offset + len(flight)] != b'\xff' * len(flight):
        raise ValueError('Native flight overlaps bank-2 code')
    rom[offset:offset + len(flight)] = flight
    tally_source = ROOT / 'src/coin_tallies.asm'
    tally_binary = output.with_suffix('.coin-tallies.bin')
    assemble(assembler, tally_source, tally_binary)
    tally = tally_binary.read_bytes()
    offset = 16 + 2 * 8192 + 0x1B00
    if len(tally) > 0x300 or rom[offset:offset + len(tally)] != b'\xff' * len(tally):
        raise ValueError('Coin tally worker overlaps bank-2 code')
    rom[offset:offset + len(tally)] = tally
    from oam_clear import assembly as oam_assembly
    oam_source = output.with_suffix('.oam.asm')
    oam_source.write_text(oam_assembly(exact_fit=True, clear_descending_tail=True, full_descending=False))
    oam_binary = output.with_suffix('.oam.bin')
    oam_listing = output.with_suffix('.oam.lst')
    assemble(assembler, oam_source, oam_binary, oam_listing)
    oam = oam_binary.read_bytes()
    if len(oam) > 0x1200:
        raise ValueError('OAM chains exceed PRG bank 1')
    rom[bank_offset + 0xE00:bank_offset + 0xE00 + len(oam)] = oam
    from score_digits import assembly as score_assembly, resident_coin_dispatch
    score_source = output.with_suffix('.score.asm')
    score_source.write_text(score_assembly(True))
    score_binary = output.with_suffix('.score.bin')
    score_listing = output.with_suffix('.score.lst')
    assemble(assembler, score_source, score_binary, score_listing)
    score = score_binary.read_bytes()
    if 0xE00 + len(oam) > 0x1400 or len(score) > 0xC00:
        raise ValueError('Score update overlaps adjacent bank-1 regions')
    rom[bank_offset + 0x1400:bank_offset + 0x1400 + len(score)] = score
    rom[priority_offset + 0x1400:priority_offset + 0x1400 + len(score)] = score
    score_symbols = symbols(score_listing)
    dispatch_source = output.with_suffix('.coin-dispatch.asm')
    dispatch_binary = output.with_suffix('.coin-dispatch.bin')
    dispatch_listing = output.with_suffix('.coin-dispatch.lst')
    dispatch_source.write_text(resident_coin_dispatch(
        score_symbols['ScoreDigitsUpdate'],
        score_symbols['ScoreDigitsClear'],
        True,
    ))
    assemble(assembler, dispatch_source, dispatch_binary, dispatch_listing)
    dispatch = dispatch_binary.read_bytes()
    for bank_start in (bank_offset, priority_offset):
        offset = bank_start + 0x1690
        if len(dispatch) > 0x70 or rom[offset:offset + len(dispatch)] != b'\xff' * len(dispatch):
            raise ValueError('Coin dispatch overlaps a bank worker')
        rom[offset:offset + len(dispatch)] = dispatch
    from vram_column import worker_assembly, dispatcher_assembly
    vram_source = output.with_suffix('.vram.asm')
    vram_source.write_text(worker_assembly())
    vram_binary = output.with_suffix('.vram.bin')
    assemble(assembler, vram_source, vram_binary)
    vram = vram_binary.read_bytes()
    if 0x1400 + len(score) > 0x1500 or len(vram) > 0xB00:
        raise ValueError('VRAM column worker overlaps adjacent bank-1 routines')
    rom[bank_offset + 0x1500:bank_offset + 0x1500 + len(vram)] = vram
    from enemy_rows import assembly as enemy_rows_assembly
    enemy_rows_source = output.with_suffix('.enemy-rows.asm')
    enemy_rows_source.write_text(enemy_rows_assembly(True))
    enemy_rows_binary = output.with_suffix('.enemy-rows.bin')
    enemy_rows_listing = output.with_suffix('.enemy-rows.lst')
    assemble(assembler, enemy_rows_source, enemy_rows_binary, enemy_rows_listing)
    enemy_rows = enemy_rows_binary.read_bytes()
    if 0x1500 + len(vram) > 0x1700 or len(enemy_rows) > 0x900:
        raise ValueError('Enemy sprite rows overlap adjacent bank-1 routines')
    rom[bank_offset + 0x1700:bank_offset + 0x1700 + len(enemy_rows)] = enemy_rows
    goomba_source = ROOT / 'src/goomba_graphics.asm'
    goomba_generated = output.with_suffix('.goomba.asm')
    goomba_generated.write_text(f'FAST_GOOMBA_DRAW = {1}\n' + goomba_source.read_text())
    goomba_binary = output.with_suffix('.goomba.bin')
    assemble(assembler, goomba_generated, goomba_binary, output.with_suffix('.goomba.lst'))
    goomba = goomba_binary.read_bytes()
    if 0x1700 + len(enemy_rows) > 0x1900 or len(goomba) > 0x700:
        raise ValueError('Goomba preparation overlaps adjacent bank-1 routines')
    rom[bank_offset + 0x1900:bank_offset + 0x1900 + len(goomba)] = goomba
    draw_geometry_source = ROOT / 'src/player_draw_geometry.asm'
    draw_geometry_generated = output.with_suffix('.draw-geometry.asm')
    draw_geometry_generated.write_text(f'FAST_PLAYER_EDGES = {1}\nPLAIN_CASTLE_FLOOR = {1}\n' + f"TryAirPageOne = ${symbols(output.with_suffix('.air.lst'))['TryAirPageOne']:04X}\n" + draw_geometry_source.read_text())
    draw_geometry_binary = output.with_suffix('.draw-geometry.bin')
    assemble(assembler, draw_geometry_generated, draw_geometry_binary)
    draw_geometry = draw_geometry_binary.read_bytes()
    if 0x1900 + len(goomba) > 0x1A00 or len(draw_geometry) > 0x100:
        raise ValueError('Player draw geometry overlaps adjacent bank-1 routines')
    rom[bank_offset + 0x1A00:bank_offset + 0x1A00 + len(draw_geometry)] = draw_geometry
    from menu_players import assembly as menu_assembly
    menu_source = output.with_suffix('.menu.asm')
    menu_source.write_text(menu_assembly(swap_asm, True, resident_player_boxes=True, latch_attract_camera=True))
    menu_binary = output.with_suffix('.menu.bin')
    assemble(assembler, menu_source, menu_binary)
    menu = menu_binary.read_bytes()
    if 0x1A00 + len(draw_geometry) > 0x1A80 or len(menu) > 0x580:
        raise ValueError('Menu player preview overlaps bank-1 helpers')
    rom[bank_offset + 0x1A80:bank_offset + 0x1A80 + len(menu)] = menu
    finish_pair = bytes.fromhex('20 80 da 20 70 ad 20 00 c0 4c')
    finish_source = ROOT / 'src/extra_pair_finish.asm'
    generated_finish = output.with_suffix('.extra-pair-finish.asm')
    finish_binary = output.with_suffix('.extra-pair-finish.bin')
    generated_finish.write_text(f'BATCH_EXTRA_PLAYER_SERVICE = {1}\nRESIDENT_PREVIOUS_ACTIONS = {0}\nPreviousExtraActions = ${0x0151:04X}\n' + finish_source.read_text())
    assemble(assembler, generated_finish, finish_binary)
    worker = finish_binary.read_bytes()
    worker_offset = bank_offset + 0x427
    if len(worker) > 0x49D - 0x427 or rom[worker_offset:worker_offset + len(worker)] != b'\xff' * len(worker):
        raise ValueError('Second-pair draw entry overlaps bank-1 data')
    rom[worker_offset:worker_offset + len(worker)] = worker
    finish_pair = bytes.fromhex('20 27 c4') + finish_pair[3:]
    finish_pair = finish_pair[:3] + bytes.fromhex('20 4b c4') + finish_pair[6:]
    finish_pair += new_symbols['RestoreNativeBank'].to_bytes(2, 'little')
    offset = bank_offset + 0xF90
    if rom[offset:offset + len(finish_pair)] != b'\xff' * len(finish_pair):
        raise ValueError('Second-pair finish overlaps bank-1 graphics')
    rom[offset:offset + len(finish_pair)] = finish_pair
    palettes_source = ROOT / 'src/player_palettes.asm'
    palettes_binary = output.with_suffix('.palettes.bin')
    assemble(assembler, palettes_source, palettes_binary)
    palettes = palettes_binary.read_bytes()
    if 0x1A80 + len(menu) > 0x1D80 or len(palettes) > 0x280:
        raise ValueError('Player palettes overlap menu or bank boundary')
    rom[bank_offset + 0x1D80:bank_offset + 0x1D80 + len(palettes)] = palettes
    goomba_extended_source = ROOT / 'src/goomba_extended.asm'
    goomba_extended_binary = output.with_suffix('.goomba-extended.bin')
    assemble(assembler, goomba_extended_source, goomba_extended_binary)
    goomba_extended = goomba_extended_binary.read_bytes()
    if 0x1D80 + len(palettes) > 0x1F00 or len(goomba_extended) > 0x100:
        raise ValueError('Extended Goomba rows overlap player palettes or bank end')
    rom[bank_offset + 0x1F00:bank_offset + 0x1F00 + len(goomba_extended)] = goomba_extended
    vram_dispatch_source = output.with_suffix('.vram-dispatch.asm')
    vram_dispatch_source.write_text(dispatcher_assembly(new_symbols['FastVRAMColumnGate']))
    vram_dispatch_binary = output.with_suffix('.vram-dispatch.bin')
    assemble(assembler, vram_dispatch_source, vram_dispatch_binary)
    vram_dispatch = vram_dispatch_binary.read_bytes()
    if len(vram_dispatch) > 0x8DA9 - 0x8D8C:
        raise ValueError('VRAM dispatcher exceeds reclaimed score-loop body')
    vram_dispatch_offset = 16 + 4 * 8192 + 0xD8C
    rom[vram_dispatch_offset:vram_dispatch_offset + len(vram_dispatch)] = vram_dispatch
    immediate_gate = bytes.fromhex('a9 03 8d 00 c0 20 00 c8 08 48 a9 06 8d 00 c0 68 28 60')
    assert len(immediate_gate) <= 0x8DBD - 0x8DA9
    immediate_gate_offset = 16 + 4 * 8192 + 0xDA9
    rom[immediate_gate_offset:immediate_gate_offset + len(immediate_gate)] = immediate_gate
    from frame_services import assembly as frame_assembly
    frame_source = output.with_suffix('.services.asm')
    frame_source.write_text(frame_assembly(True, grouped_timers=True))
    frame_binary = output.with_suffix('.services.bin')
    frame_listing = output.with_suffix('.services.lst')
    assemble(assembler, frame_source, frame_binary, frame_listing)
    frame = frame_binary.read_bytes()
    frame_offset = 16 + 0x1100
    if len(frame) > 0xF00 or rom[frame_offset:frame_offset + len(frame)] != b'\xff' * len(frame):
        raise ValueError('Frame services do not fit unused PRG bank 0 space')
    rom[frame_offset:frame_offset + len(frame)] = frame
    side_source = ROOT / 'src/cached_side_probe.asm'
    side_binary = output.with_suffix('.side.bin')
    assemble(assembler, side_source, side_binary, output.with_suffix('.side.lst'))
    side = side_binary.read_bytes()
    if len(side) > 0xE696 - 0xE657:
        raise ValueError('Cached side probe exceeds reclaimed native body')
    side_offset = 16 + 7 * 8192 + 0xE657 - 0xE000
    rom[side_offset:side_offset + 0xE696 - 0xE657] = side + b'\xff' * (0xE696 - 0xE657 - len(side))
