"""Assemble and install the resident terrain, rendering and score workers."""

from pathlib import Path

from .assembler import assemble, symbols
from .image import CartridgeImage
from .layout import (
    NATIVE_FRAME_CALLS_START,
    NATIVE_FRAME_CALLS_END,
    BALANCE_CALLS,
)
from .paths import ROOT


def link_wram(image: CartridgeImage, output: Path, assembler: str, new_symbols: dict[str, int]) -> None:
    from immediate_scores import DIRECT_SCORE_HUD
    from score_digits import fast_resident_coin_digits
    from sprite_priority import PRIORITY_PENDING, deferred_dma

    rom = image.data
    bank_offset = 16 + 8192
    compact_listing = output.with_suffix('.compact-hud.lst')
    dispatch_listing = output.with_suffix('.coin-dispatch.lst')
    chr_listing = output.with_suffix('.chr-layout.lst')
    wram_terrain_base = 0x6E00
    from wram_draw import BANK0_LOADER, BANK0_PAYLOAD, WRAM_BASE, loader_assembly, wram_assembly
    bank2_pages = 0
    extra_segments = []
    run_pairb_addr = None
    first_blank_worker = None
    from wram_terrain import BANK2_PAYLOAD
    terrain_asm = output.with_suffix('.wram-terrain.asm')
    terrain_bin = output.with_suffix('.wram-terrain.bin')
    terrain_lst = output.with_suffix('.wram-terrain.lst')
    from wram_pairb import BANK3_COLD_BASE, BANK3_COLD_LIMIT, assembly as wram_pairb_assembly, cold_assembly as wram_pairb_cold_assembly
    cold_asm = output.with_suffix('.pairb-cold.asm')
    cold_bin = output.with_suffix('.pairb-cold.bin')
    cold_lst = output.with_suffix('.pairb-cold.lst')
    cold_asm.write_text(wram_pairb_cold_assembly(base_addr=BANK3_COLD_BASE))
    assemble(assembler, cold_asm, cold_bin, cold_lst)
    cold_bytes = cold_bin.read_bytes()
    if len(cold_bytes) > BANK3_COLD_LIMIT - BANK3_COLD_BASE:
        raise ValueError(f'Pair-B Bank-3 cold code ({len(cold_bytes)}B) exceeds Bank 3 slot')
    cold_off = 16 + 3 * 8192 + (BANK3_COLD_BASE - 0xC000)
    if rom[cold_off:cold_off + len(cold_bytes)] != b'\xff' * len(cold_bytes):
        raise ValueError('Pair-B Bank-3 cold code overlaps Bank 3 data')
    rom[cold_off:cold_off + len(cold_bytes)] = cold_bytes
    cold_terrain_addrs = None
    from terrain_cold import BANK2_P3P4_SIDE, BANK2_P3P4_EDGE, BANK2_P3P4_COLD_MISC, BANK2_P3P4_HEAD, BANK2_P1P2_HEAD, BANK2_P1P2_BUMP, BANK2_MINISWAP_BUMP, BANK2_P1P2_SIDE, BANK2_P3P4_BUMP, BANK1_P3P4_FLOATEY, BANK1_P3P4_COMMIT, BANK1_P3P4_ENEMY_A, BANK1_P3P4_ENEMY_B, BANK1_P3P4_STOMP, BANK1_P3P4_KICK_TURN, BANK1_P3P4_TURN, BANK1_P3P4_INJURE, BANK3_P3P4_PLAT_A, BANK3_P3P4_PLAT_B, BANK3_P3P4_JUMP, assembly_p3p4_side, assembly_p3p4_edge, assembly_p3p4_cold_misc, assembly_p3p4_head, assembly_p1p2_head, assembly_p1p2_bump, assembly_p3p4_bump, assembly_miniswap_bump, assembly_p1p2_side, assembly_p3p4_floatey, assembly_p3p4_commit, assembly_p3p4_enemy_a, assembly_p3p4_enemy_b, assembly_p3p4_stomp, assembly_p3p4_kick_turn, assembly_p3p4_turn, assembly_p3p4_injure, assembly_p3p4_plat_a, assembly_p3p4_plat_b, assembly_p3p4_jump
    kt_asm = output.with_suffix('.tc-p3p4_kick_turn.asm')
    kt_bin = output.with_suffix('.tc-p3p4_kick_turn.bin')
    kt_lst = output.with_suffix('.tc-p3p4_kick_turn.lst')
    kt_asm.write_text(assembly_p3p4_kick_turn())
    assemble(assembler, kt_asm, kt_bin, kt_lst)
    kt_bytes = kt_bin.read_bytes()
    kt_cap = 0xDE80 - BANK1_P3P4_KICK_TURN
    if len(kt_bytes) > kt_cap:
        raise ValueError(f'Cold combat kick_turn ({len(kt_bytes)}B) exceeds Bank 1 slot ({kt_cap}B)')
    kt_off = 16 + 1 * 8192 + (BANK1_P3P4_KICK_TURN - 0xC000)
    if rom[kt_off:kt_off + len(kt_bytes)] != b'\x00' * len(kt_bytes):
        raise ValueError(f'Cold combat kick_turn overlaps Bank 1 at ${BANK1_P3P4_KICK_TURN:04X}')
    rom[kt_off:kt_off + len(kt_bytes)] = kt_bytes
    kt_syms = symbols(kt_lst)
    tc_specs = [
        ('p3p4_side', 2, BANK2_P3P4_SIDE, 0xC900 - BANK2_P3P4_SIDE, assembly_p3p4_side(), b'\xff'),
        ('p3p4_edge', 2, BANK2_P3P4_EDGE, BANK2_P3P4_COLD_MISC - BANK2_P3P4_EDGE, assembly_p3p4_edge(), b'\xff'),
        ('p3p4_cold_misc', 2, BANK2_P3P4_COLD_MISC, 0xCB00 - BANK2_P3P4_COLD_MISC, assembly_p3p4_cold_misc(), b'\xff'),
        ('p3p4_head', 2, BANK2_P3P4_HEAD, 0xCC00 - BANK2_P3P4_HEAD, assembly_p3p4_head(), b'\xff'),
        ('p1p2_head', 2, BANK2_P1P2_HEAD, 0xCE00 - BANK2_P1P2_HEAD, assembly_p1p2_head(), b'\xff'),
        ('p3p4_bump', 2, BANK2_P3P4_BUMP, 0xD700 - BANK2_P3P4_BUMP, assembly_p3p4_bump(), b'\xff'),
        (
            'miniswap_bump',
            2,
            BANK2_MINISWAP_BUMP,
            0xD800 - BANK2_MINISWAP_BUMP,
            assembly_miniswap_bump(striker_velocity_only=True),
            b'\xff',
        ),
        ('p1p2_side', 2, BANK2_P1P2_SIDE, 0xDB00 - BANK2_P1P2_SIDE, assembly_p1p2_side(), b'\xff'),
        ('p1p2_bump', 2, BANK2_P1P2_BUMP, 0xDE00 - BANK2_P1P2_BUMP, assembly_p1p2_bump(), b'\xff'),
        ('p3p4_floatey', 1, BANK1_P3P4_FLOATEY, 0xC500 - BANK1_P3P4_FLOATEY, assembly_p3p4_floatey(), b'\xff'),
        ('p3p4_commit', 1, BANK1_P3P4_COMMIT, 0xCF90 - BANK1_P3P4_COMMIT, assembly_p3p4_commit(), b'\xff'),
        ('p3p4_turn', 1, BANK1_P3P4_TURN, 0xDF00 - BANK1_P3P4_TURN, assembly_p3p4_turn(), b'\xff'),
        ('p3p4_injure', 1, BANK1_P3P4_INJURE, 0xE000 - BANK1_P3P4_INJURE, assembly_p3p4_injure(), b'\xff'),
        (
            'p3p4_stomp',
            1,
            BANK1_P3P4_STOMP,
            0xD690 - BANK1_P3P4_STOMP,
            assembly_p3p4_stomp(injure_dir_gate_addr=kt_syms['ColdInjureDirGate']),
            b'\xff',
        ),
        ('p3p4_enemy', 1, BANK1_P3P4_ENEMY_A, 0xD000 - BANK1_P3P4_ENEMY_A, assembly_p3p4_enemy_a(), b'\xff'),
        (
            'p3p4_enemy_b',
            1,
            BANK1_P3P4_ENEMY_B,
            0xD900 - BANK1_P3P4_ENEMY_B,
            assembly_p3p4_enemy_b(
                shell_kick_addr=kt_syms['ColdShellKick'],
                stomp_addr=BANK1_P3P4_STOMP,
                injure_turn_gate_addr=kt_syms['ColdInjureTurnGate'],
                injure_dir_gate_addr=kt_syms['ColdInjureDirGate'],
            ),
            b'\xff',
        ),
        ('p3p4_plat', 3, BANK3_P3P4_PLAT_A, 0xC900 - BANK3_P3P4_PLAT_A, assembly_p3p4_plat_a(), b'\xff'),
        ('p3p4_plat_b', 3, BANK3_P3P4_PLAT_B, 0xCC00 - BANK3_P3P4_PLAT_B, assembly_p3p4_plat_b(), b'\xff'),
        ('p3p4_jump', 3, BANK3_P3P4_JUMP, 0xC600 - BANK3_P3P4_JUMP, assembly_p3p4_jump(), b'\x00'),
    ]
    from terrain_cold import BANK3_FALLING_PLATFORM, BANK3_FALLING_FIELDS, BANK3_FALLING_DISPATCH, assembly_falling_platform
    wrapper, fields, dispatch = assembly_falling_platform()
    tc_specs.extend((
        ('falling_platform', 3, BANK3_FALLING_PLATFORM, 0xC900 - BANK3_FALLING_PLATFORM, wrapper, b'\xff'),
        ('falling_fields', 3, BANK3_FALLING_FIELDS, 0xCB00 - BANK3_FALLING_FIELDS, fields, b'\xff'),
        ('falling_dispatch', 3, BANK3_FALLING_DISPATCH, 0xC600 - BANK3_FALLING_DISPATCH, dispatch, b'\x00'),
    ))
    cold_terrain_addrs = {}
    for name, bank_i, base_a, cap, src, pad_byte in tc_specs:
        tc_asm = output.with_suffix(f'.tc-{name}.asm')
        tc_bin = output.with_suffix(f'.tc-{name}.bin')
        tc_asm.write_text(src)
        assemble(assembler, tc_asm, tc_bin)
        tc_bytes = tc_bin.read_bytes()
        if len(tc_bytes) > cap:
            raise ValueError(f'Cold terrain {name} ({len(tc_bytes)}B) exceeds Bank {bank_i} slot ({cap}B)')
        tc_off = 16 + bank_i * 8192 + (base_a - 0xC000)
        if rom[tc_off:tc_off + len(tc_bytes)] != pad_byte * len(tc_bytes):
            raise ValueError(f'Cold terrain {name} overlaps Bank {bank_i} at ${base_a:04X}')
        rom[tc_off:tc_off + len(tc_bytes)] = tc_bytes
        cold_terrain_addrs[name] = base_a
    terrain_source = wram_pairb_assembly(
        new_symbols['ColumnNibble'],
        new_symbols['SwapPairs'],
        new_symbols['RunResidentProjectilePass'],
        new_symbols['CheckPairBPlatform'],
        new_symbols['@chk_eloop'],
        new_symbols['@ordinary_enemy'],
        base_addr=wram_terrain_base,
        floor_table_addr=0x6D00,
        cold_base_addr=BANK3_COLD_BASE,
        cold_terrain_addrs=cold_terrain_addrs,
        enemy_bounds_gate_addr=new_symbols['EnemyBoundsGate'],
        record_enemy_gfx_addr=new_symbols['RecordEnemyGraphics'],
        physical_spring_dispatch=True,
        inert_pipe_floor=True,
        balance_early_physics=True,
    )
    terrain_source += f'\nBALANCE_EARLY_PHYSICS = {1}\n'
    terrain_source += f'BALANCE_SHARED_LOADS = {1}\n'
    terrain_source += '\n' + (ROOT / 'src/balance_platform.asm').read_text()
    terrain_source += '\n' + (ROOT / 'src/balance_shared.asm').read_text()
    terrain_asm.write_text(terrain_source)
    assemble(assembler, terrain_asm, terrain_bin, terrain_lst)
    terrain_payload = terrain_bin.read_bytes()
    terrain_syms = symbols(terrain_lst)
    image.replace_native(
        6,
        0xCA0C,
        bytes.fromhex('98d4'),
        terrain_syms['RunBalanceWithExtraOwner'].to_bytes(2, 'little'),
    )
    for call, worker in BALANCE_CALLS:
        image.place_reserved(call, call + 3, b'\x20' + terrain_syms[worker].to_bytes(2, 'little'))
    run_pairb_addr = terrain_syms['RunResidentPairB']
    from native_players import bank1_p1p2_assembly, bank1_p1p2_helper_segments
    p12_src = output.with_suffix('.native-p1p2.asm')
    p12_bin = output.with_suffix('.native-p1p2.bin')
    p12_lst = output.with_suffix('.native-p1p2.lst')
    p12_src.write_text(bank1_p1p2_assembly(
        terrain_syms['RunP1P2TerrainFromB1'],
        terrain_syms['RunP1P2FallbackFromB1'],
        terrain_syms['RunP1P2PitFromB1'],
    ))
    assemble(assembler, p12_src, p12_bin, p12_lst)
    p12_bytes = p12_bin.read_bytes()
    if len(p12_bytes) > 0x900 - 0x500 or rom[bank_offset + 0x500:bank_offset + 0x500 + len(p12_bytes)] != b'\xff' * len(p12_bytes):
        raise ValueError(f'Native P1/P2 engine ({len(p12_bytes)}B) exceeds Bank-1 $C500..$C8FF')
    rom[bank_offset + 0x500:bank_offset + 0x500 + len(p12_bytes)] = p12_bytes
    for h_addr, h_src in bank1_p1p2_helper_segments().items():
        hs = output.with_suffix(f'.p1p2-h-{h_addr:04x}.asm')
        hb = hs.with_suffix('.bin')
        hs.write_text(h_src)
        assemble(assembler, hs, hb)
        hc = hb.read_bytes()
        hoff = bank_offset + h_addr - 0xC000
        if hoff + len(hc) > bank_offset + 8192 or rom[hoff:hoff + len(hc)] != b'\xff' * len(hc):
            raise ValueError(f'Native P1/P2 helper overlaps Bank-1 ${h_addr:04X} ({len(hc)}B)')
        rom[hoff:hoff + len(hc)] = hc
    p12_entry = symbols(p12_lst)['RunNativeP1P2']
    image.place_reserved(
        NATIVE_FRAME_CALLS_START,
        NATIVE_FRAME_CALLS_END,
        bytes.fromhex('a9 01 8d 00 c0 20') + p12_entry.to_bytes(2, 'little') + bytes.fromhex('a9 06 8d 00 c0 4c e5 ac ea'),
    )
    if 'FastEnemyBoundBoxWRAM' in terrain_syms:
        image.replace_native(
            6,
            0xC94F,
            b'\x20' + new_symbols['EnemyBoundsGate'].to_bytes(2, 'little'),
            b'\x20' + terrain_syms['FastEnemyBoundBoxWRAM'].to_bytes(2, 'little'),
        )
    if 'FastEnemyGroundBG' in terrain_syms:
        image.replace_native(
            6,
            0xC952,
            bytes.fromhex('20 33 e2'),
            b'\x20' + terrain_syms['FastEnemyGroundBG'].to_bytes(2, 'little'),
        )
    if 'FastEnemyGfxGateWRAM' in terrain_syms:
        old_fg = new_symbols['FastEnemyGraphicsGate'].to_bytes(2, 'little')
        new_fg = terrain_syms['FastEnemyGfxGateWRAM'].to_bytes(2, 'little')
        image.replace_native(6, 0xC941, b'\x4c' + old_fg, b'\x4c' + new_fg)
        image.replace_native(6, 0xC94C, b'\x20' + old_fg, b'\x20' + new_fg)
    from fast_enemy_draw import BANK1_FAST_ENEMY, BANK1_FAST_SHELL, BANK1_FAST_PODOBOO, BANK1_FAST_PODOBOO_FALL, BANK1_FAST_ASYM, BANK1_FAST_SYM_TRAMP, assembly_main as fast_enemy_main_asm, assembly_asym as fast_enemy_asym_asm, assembly_podoboo as fast_enemy_podoboo_asm, assembly_podoboo_fall as fast_enemy_podoboo_fall_asm, assembly_sym_tramp as fast_enemy_sym_tramp_asm, assembly_shell as fast_enemy_shell_asm
    pod_s = output.with_suffix('.fast-podoboo-b1.asm')
    pod_b = output.with_suffix('.fast-podoboo-b1.bin')
    pod_l = output.with_suffix('.fast-podoboo-b1.lst')
    pod_s.write_text(fast_enemy_podoboo_asm())
    assemble(assembler, pod_s, pod_b, pod_l)
    pod_c = pod_b.read_bytes()
    pod_off = bank_offset + BANK1_FAST_PODOBOO - 0xC000
    if len(pod_c) > 0xCE00 - BANK1_FAST_PODOBOO or rom[pod_off:pod_off + len(pod_c)] != b'\xff' * len(pod_c):
        raise ValueError(f'fast-podoboo-b1 ({len(pod_c)}B) exceeds or overlaps Bank-1 ${BANK1_FAST_PODOBOO:04X}')
    rom[pod_off:pod_off + len(pod_c)] = pod_c
    sym_body_addr = symbols(pod_l)['FastSymDrawBody']
    for ename, eaddr, ecap, esrc, epad in (
        ('fast-enemy-b1', BANK1_FAST_ENEMY, 0xC900 - BANK1_FAST_ENEMY, fast_enemy_main_asm(), b'\xff'),
        ('fast-asym-b1', BANK1_FAST_ASYM, 0xD500 - BANK1_FAST_ASYM, fast_enemy_asym_asm(), b'\xff'),
        (
            'fast-podoboo-fall-b1',
            BANK1_FAST_PODOBOO_FALL,
            0xCD80 - BANK1_FAST_PODOBOO_FALL,
            fast_enemy_podoboo_fall_asm(),
            b'\xff',
        ),
        (
            'fast-sym-tramp-b1',
            BANK1_FAST_SYM_TRAMP,
            0xD700 - BANK1_FAST_SYM_TRAMP,
            fast_enemy_sym_tramp_asm(sym_body_addr),
            b'\xff',
        ),
        ('fast-shell-b1', BANK1_FAST_SHELL, 0xCA40 - BANK1_FAST_SHELL, fast_enemy_shell_asm(), b'\x00'),
    ):
        es = output.with_suffix(f'.{ename}.asm')
        eb = output.with_suffix(f'.{ename}.bin')
        es.write_text(esrc)
        assemble(assembler, es, eb)
        ec = eb.read_bytes()
        eoff = bank_offset + eaddr - 0xC000
        if len(ec) > ecap or rom[eoff:eoff + len(ec)] != epad * len(ec):
            raise ValueError(f'{ename} ({len(ec)}B) exceeds or overlaps Bank-1 ${eaddr:04X}')
        rom[eoff:eoff + len(ec)] = ec
    b2_limit = 0xC800
    rom_slots = [
        (2, BANK2_PAYLOAD, b2_limit - BANK2_PAYLOAD),
        (1, 0xCA80, 0x0180),
        (3, 0xCA07, 0x00F9),
        (3, 0xDF3C, 0x00C0),
        (3, 0xC747, 0x00B9),
        (3, 0xC86D, 0x0093),
    ]
    rom_slots.pop(2)
    rom_slots.insert(1, (2, 0xCE60, 0x01A0))
    if wram_terrain_base + len(terrain_payload) > 0x7C00:
        raise ValueError('Resident terrain overlaps the WRAM CHR usage table')
    first_blank_worker = 0xD07F
    tail_rom = 0xDF60
    main_tail_size = 0xE000 - tail_rom
    extra_tail_rom = 0xD0C8
    extra_tail_size = 0x38
    bank3_tail_rom = 0xCA96
    bank3_tail_size = 0x66
    tail_size = main_tail_size + extra_tail_size + bank3_tail_size
    tail_ram = wram_terrain_base + len(terrain_payload) - tail_size
    tail_data = terrain_payload[-tail_size:]
    image.replace_native(0, tail_rom - 0x4000, b'\xff' * main_tail_size, tail_data[:main_tail_size])
    extra_copy, bank3_worker = ('', '')
    if extra_tail_size:
        extra_end = main_tail_size + extra_tail_size
        image.replace_native(
            0,
            extra_tail_rom - 0x4000,
            b'\xff' * extra_tail_size,
            tail_data[main_tail_size:extra_end],
        )
        extra_copy = f'    LDX #${extra_tail_size - 1:02X}\n@extra_copy:\n    LDA ${extra_tail_rom:04X},X\n    STA ${tail_ram + main_tail_size:04X},X\n    DEX\n    BPL @extra_copy\n'
    if bank3_tail_size:
        bank3_offset = 16 + 3 * 8192 + (bank3_tail_rom - 0xC000)
        if rom[bank3_offset:bank3_offset + bank3_tail_size] != b'\xff' * bank3_tail_size:
            raise ValueError('Early balance loader overlaps bank-3 data')
        rom[bank3_offset:bank3_offset + bank3_tail_size] = tail_data[extra_end:]
        relay_ram = 0x7D00
        bank3_boot_addr = 0xD218
        bank3_boot_call = f'    JSR ${bank3_boot_addr:04X}\n'
        extra_copy += f'    LDX # Bank3CopyEnd-Bank3Copy-1\n@relay:\n    LDA Bank3Copy,X\n    STA ${relay_ram:04X},X\n    DEX\n    BPL @relay\n    JSR ${relay_ram:04X}\n'
        bank3_worker = f'Bank3Copy:\n    LDA #$03\n    STA $C000\n    LDX #${bank3_tail_size - 1:02X}\n@bank3_copy:\n    LDA ${bank3_tail_rom:04X},X\n    STA ${tail_ram + extra_end:04X},X\n    DEX\n    BPL @bank3_copy\n{bank3_boot_call}    LDA #$00\n    STA $C000\n    RTS\nBank3CopyEnd:\n'
    from immediate_scores import WRAM_EXCHANGE, wram_physical_award_assembly
    score_src = output.with_suffix('.score-exchange.asm')
    score_bin = output.with_suffix('.score-exchange.bin')
    score_body = wram_physical_award_assembly(symbols(compact_listing)['CompactStatusEnd'], pad_end=False)
    dispatch_entries = symbols(dispatch_listing)
    score_body += fast_resident_coin_digits(
        dispatch_entries['CoinExchangeFallback'],
        dispatch_entries['ExchangeCoinDigits'],
    )
    score_body += deferred_dma()
    score_src.write_text(score_body)
    assemble(assembler, score_src, score_bin)
    score_code = score_bin.read_bytes()
    half = 74
    if not 148 <= len(score_code) <= 256:
        raise ValueError('Unexpected WRAM score exchange size')
    loader_src = output.with_suffix('.score-exchange-boot.asm')
    loader_bin = output.with_suffix('.score-exchange-boot.bin')
    score_boot_init = f'    LDA #$00\n    STA ${DIRECT_SCORE_HUD:04X}\n'
    if len(score_code) > 148:
        coins_src = output.with_suffix('.coin-digits-boot.asm')
        coins_bin = output.with_suffix('.coin-digits-boot.bin')
        tail = score_code[148:]
        usage = symbols(chr_listing)['LayoutUsageUpper']
        pending_init = f'    STA ${PRIORITY_PENDING:04X}\n'
        coins_src.write_text(f'.org ${bank3_boot_addr:04X}\n    LDX #$7F\n@usage:\n    LDA ${usage:04X},X\n    STA $7C80,X\n    LDA #$00\n    STA $7C00,X\n    DEX\n    BPL @usage\n{pending_init}    LDX #${len(tail) - 1:02X}\n@coin_digits:\n    LDA CoinDigitPayload,X\n    STA ${WRAM_EXCHANGE + 148:04X},X\n    DEX\n    BPL @coin_digits\n    RTS\nCoinDigitPayload:\n')
        assemble(assembler, coins_src, coins_bin)
        boot = coins_bin.read_bytes() + tail
        if bank3_boot_addr + len(boot) > BANK3_COLD_BASE:
            raise ValueError('Bank-3 boot worker exceeds reclaimed layout table')
        image.replace_native(3, bank3_boot_addr, b'\xff' * len(boot), boot)
    loader_src.write_text(f'.org $CD26\n    LDX #${half - 1:02X}\n@copy:\n    LDA $CD40,X\n    STA ${WRAM_EXCHANGE:04X},X\n    LDA $CDAA,X\n    STA ${WRAM_EXCHANGE + half:04X},X\n    DEX\n    BPL @copy\n{score_boot_init}    RTS\n')
    assemble(assembler, loader_src, loader_bin)
    score_loader = loader_bin.read_bytes()
    if len(score_loader) > 0xCD40 - 0xCD26:
        raise ValueError('Score copy overlaps the first payload')
    image.replace_native(0, 0x8D26, b'\xea' * len(score_loader), score_loader)
    image.replace_native(0, 0x8D40, b'\xea' * half, score_code[:half])
    image.replace_native(0, 0x8DAA, b'\xea' * half, score_code[half:148])
    extra_copy += '    JSR $CD26\n'
    terrain_payload = terrain_payload[:-tail_size]
    copy_src = output.with_suffix('.balance-boot.asm')
    copy_bin = output.with_suffix('.balance-boot.bin')
    copy_src.write_text(f'.org ${first_blank_worker:04X}\n    LDX #$00\n@copy:\n    LDA ${tail_rom:04X},X\n    STA ${tail_ram:04X},X\n    INX\n    CPX #${main_tail_size:02X}\n    BNE @copy\n{extra_copy}    LDA #$00\n    STA $62C0\n    RTS\n' + bank3_worker)
    assemble(assembler, copy_src, copy_bin)
    copy_code = copy_bin.read_bytes()
    image.replace_native(0, first_blank_worker - 0x4000, b'\xff' * len(copy_code), copy_code)
    pos = 0
    for bank, src, cap in rom_slots:
        if pos >= len(terrain_payload):
            break
        chunk_len = min(cap, len(terrain_payload) - pos)
        chunk = terrain_payload[pos:pos + chunk_len]
        rom_off = 16 + bank * 8192 + (src - 0xC000)
        pad_byte = b'\x00' if (bank, src) == (2, 0xCE60) else b'\xff'
        if rom[rom_off:rom_off + chunk_len] != pad_byte * chunk_len:
            raise ValueError(f'WRAM segment overlaps Bank {bank} ${src:04X}')
        rom[rom_off:rom_off + chunk_len] = chunk
        extra_segments.append((bank, src, wram_terrain_base + pos, chunk_len))
        pos += chunk_len
    if pos < len(terrain_payload):
        raise ValueError(f'WRAM payload ({len(terrain_payload)}B) exceeds total ROM segment capacity ({pos}B)')
    bank2_pages = 1
    wram_asm = output.with_suffix('.wram-draw.asm')
    wram_bin = output.with_suffix('.wram-draw.bin')
    wram_lst = output.with_suffix('.wram-draw.lst')
    wram_asm.write_text(wram_assembly(
        bank2_pages=bank2_pages,
        resident_pairb=True,
        swap_pairs_addr=new_symbols['SwapPairs'],
        extra_segments=extra_segments,
        include_floor_table=True,
        overlap_copy_tails=True,
        cold_clip_addr=BANK3_COLD_BASE + 3,
    ))
    assemble(assembler, wram_asm, wram_bin, wram_lst)
    wram_payload = wram_bin.read_bytes()
    loader_src, loader_pages = loader_assembly(
        len(wram_payload),
        bank2_pages=bank2_pages,
        before_first_blank=first_blank_worker,
    )
    if WRAM_BASE + loader_pages * 256 > wram_terrain_base:
        raise ValueError(f'WRAM draw ({len(wram_payload)}B, {loader_pages} pages) overlaps terrain at ${wram_terrain_base:04X}')
    loader_asm = output.with_suffix('.wram-loader.asm')
    loader_bin = output.with_suffix('.wram-loader.bin')
    loader_asm.write_text(loader_src)
    assemble(assembler, loader_asm, loader_bin)
    loader_bytes = loader_bin.read_bytes()
    if len(loader_bytes) > BANK0_PAYLOAD - BANK0_LOADER:
        raise ValueError(f'WRAM loader ({len(loader_bytes)}B) overlaps payload')
    b0_loader_off = 16 + (BANK0_LOADER - 0xC000)
    b0_payload_off = 16 + (BANK0_PAYLOAD - 0xC000)
    padded = wram_payload.ljust(loader_pages * 256, b'\xff')
    if rom[b0_loader_off:b0_loader_off + len(loader_bytes)] != b'\xff' * len(loader_bytes):
        raise ValueError('WRAM loader overlaps Bank 0 data')
    if rom[b0_payload_off:b0_payload_off + len(padded)] != b'\xff' * len(padded):
        raise ValueError('WRAM payload overlaps Bank 0 data')
    rom[b0_loader_off:b0_loader_off + len(loader_bytes)] = loader_bytes
    rom[b0_payload_off:b0_payload_off + len(padded)] = padded
    if bank2_pages > 0:
        image.replace_native(
            7,
            0xFF9D,
            bytes.fromhex('ad 02 20 10 fb ad 02 20 10 fb'),
            b'\x20' + new_symbols['LoadWRAMAndWaitVBL2'].to_bytes(2, 'little') + b'\xea' * 7,
        )
    else:
        image.replace_native(
            7,
            0xFFA2,
            bytes.fromhex('ad 02 20 10 fb'),
            b'\x20' + new_symbols['LoadWRAMAndWaitVBL2'].to_bytes(2, 'little') + b'\xea\xea',
        )
    swap_call = b'\x20' + new_symbols['SwapPairs'].to_bytes(2, 'little')
    image.replace_native(7, new_symbols['@entrance_ready'] - 6, swap_call, b'\xea' * 3)
    after_draw = new_symbols['@pb_endw'] + 3
    image.replace_native(
        7,
        new_symbols['@cp_jp_done'],
        swap_call + bytes.fromhex('a9 02 8d 62 04'),
        b'\x20' + run_pairb_addr.to_bytes(2, 'little') + b'\x4c' + after_draw.to_bytes(2, 'little') + b'\xea\xea',
    )
