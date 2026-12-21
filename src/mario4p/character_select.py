"""Assemble the opt-in local character-select cartridge."""

from pathlib import Path

from .assembler import assemble, symbols
from .paths import SOURCE_ROOT


def install_character_select(rom: bytearray, output: Path, assembler: str) -> bytearray:
    from frame_services import four_score_reader
    from title_packets import title_text

    bank_size = 8192

    def assemble_code(name, text, labels=None):
        source = output.with_suffix(f'.{name}.asm')
        binary = source.with_suffix('.bin')
        source.write_text(text, encoding='ascii')
        listing = source.with_suffix('.lst') if labels is not None else None
        assemble(assembler, source, binary, listing)
        if labels is not None:
            labels.update(symbols(listing))
        return binary.read_bytes()

    def replace(bank, address, expected, replacement):
        offset = 16 + bank * bank_size + (address & 0x1fff)
        if len(expected) != len(replacement) or rom[offset:offset + len(expected)] != expected:
            raise ValueError(f'Unexpected selector patch site in bank {bank} at ${address:04X}.')
        rom[offset:offset + len(replacement)] = replacement

    def menu_line(row, column, label):
        address = 0x2000 + row * 32 + column
        values = (address >> 8, address & 255, len(label), *title_text(label))
        return '.db ' + ','.join(f'${byte:02X}' for byte in values)

    life_hook_offset = 16 + 4 * bank_size + 0x51D
    life_hook = bytes(rom[life_hook_offset:life_hook_offset + 3])
    if life_hook[0] != 0x20:
        raise ValueError('Expected the original life-screen sprite call.')
    life_draw = int.from_bytes(life_hook[1:], 'little')
    source_names = ('character_selection_entry.asm', 'character_selection.asm', 'character_selection_video.asm')
    menu = f'LifeScreenDraw = ${life_draw:04X}\n'
    menu += '\n'.join((SOURCE_ROOT / name).read_text(encoding='ascii') for name in source_names)
    menu += '\n' + '\n'.join(four_score_reader('SelectionReadComplete'))
    menu += '\nPreviewPackets:\n' + '\n'.join(menu_line(row, column, label) for row, column, label in (
        (4, 8, 'SELECT CHARACTER'), (7, 12, '4 PLAYERS'),
        (10, 11, 'MARIO'), (13, 11, 'LUIGI'), (16, 11, 'TOAD'), (19, 11, 'PEACH'),
        (21, 9, 'UP DOWN  MOVE'), (23, 7, 'A CONFIRM  B UNLOCK'),
        (25, 3, 'START PLAY WHEN ALL READY'),
        (27, 3, 'P1 START AND SELECT  BACK'),
    )) + '\n.db 0\n'
    flag_worker = 0x7E00
    flag_labels = {}
    flag = assemble_code('selector-flag', (SOURCE_ROOT / 'character_selection_flag.asm').read_text(encoding='ascii'), flag_labels)
    if len(flag) > 0x80:
        raise ValueError('The selection flagpole adapter exceeds its WRAM reservation.')
    # Resolve the resident display map and the cold bank's entry points.
    hud_source = (SOURCE_ROOT / 'character_selection_hud.asm').read_text(encoding='ascii')
    def assemble_hud(native_header, compact_header, labels):
        constants = (
            f"SelectedTimerIfExtra = ${flag_labels['SelectedTimerIfExtra']:04X}\n"
            f"OrderedNativeHeader = ${native_header:04X}\n"
            f"OrderedCompactHeader = ${compact_header:04X}\n"
        )
        return assemble_code('selector-hud', constants + hud_source, labels)

    hud_labels = {}
    assemble_hud(0xC000, 0xC000, hud_labels)
    room_labels = {}
    room_source = f"PortIdentity = ${hud_labels['PortIdentity']:04X}\n"
    room_source += (SOURCE_ROOT / 'warp_room.asm').read_text(encoding='ascii')
    room_source += '\n' + (SOURCE_ROOT / 'ordered_display.asm').read_text(encoding='ascii')
    room_source += '\nRestoreRespawnBank = $7D58\n'
    room_source += (SOURCE_ROOT / 'local_respawn.asm').read_text(encoding='ascii')
    room = assemble_code('shared-room', room_source, room_labels)
    if len(room) > bank_size:
        raise ValueError('Cold room/display adapters exceed PRG bank 9.')
    checked_labels = {}
    hud = assemble_hud(room_labels['OrderedNativeHeader'], room_labels['OrderedCompactHeader'], checked_labels)
    if checked_labels != hud_labels:
        raise ValueError('Display workers moved during linking.')
    if len(hud) > 0x6100 - 0x6041:
        raise ValueError('Selected HUD overlaps the native VRAM queue.')

    # Keep the fixed timer entry at $7EF3, now behind a cold text worker.
    life_worker = 0x7EC0
    life_filter = assemble_code('selector-life-filter', f"""
.org ${life_worker:04X}
    CMP #$01
    BEQ @life
    JMP $8653
@life:
    JSR $8653
    LDA #$09
    STA $C000
    JSR ${room_labels['OrderedLifeText']:04X}
    LDA #$06
    STA $C000
    RTS
.pad $7EF3,$EA
SelectedTimerSwap:
    LDA $0461
    PHA
    JSR ${flag_labels['PrepareSelectedPair']:04X}
    JSR $B6A9
    JMP ${flag_labels['RestoreSelectedPair']:04X}
""")
    if len(life_filter) > 0x40:
        raise ValueError('The life-text adapter overlaps the native WRAM page.')
    bonus = assemble_code('selector-bonus', (SOURCE_ROOT / 'character_selection_bonus.asm').read_text(encoding='ascii'))
    bonus_extra = assemble_code('selector-bonus-extra', (SOURCE_ROOT / 'character_selection_bonus_extra.asm').read_text(encoding='ascii'))
    publication = bytes(rom[16 + 0xE3E:16 + 0xEA4])
    # The existing loader uses the first bytes of $7D00 for its transient
    # terrain relay. Reserve the upper half for the per-party pad routine.
    pad_worker = 0x7D80
    menu += f"""
BindSelectedPorts:
    LDX #${len(publication) - 1:02X}
@copy:
    LDA SelectedPortTemplate,X
    STA ${pad_worker:04X},X
    DEX
    BPL @copy
"""
    for slot in range(4):
        loads = [i for i in range(len(publication) - 1) if publication[i:i + 2] == bytes((0xA5, slot))]
        edges = [i for i in range(len(publication) - 1) if publication[i:i + 2] == bytes((0x25, slot))]
        if len(loads) != 2 or len(edges) != 1:
            raise ValueError(f'Expected two input loads and one rising-edge mask for slot {slot}.')
        menu += f"""
    LDY ${0x7FFA + slot:04X}
    LDA #$A5
    CPY #$04
    BCC @emit_slot_{slot}
    LDY #$00
    LDA #$A9
@emit_slot_{slot}:
"""
        for offset in loads:
            menu += f'    STA ${pad_worker + offset:04X}\n    STY ${pad_worker + offset + 1:04X}\n'
        menu += f'    EOR #$80\n    STA ${pad_worker + edges[0]:04X}\n    STY ${pad_worker + edges[0] + 1:04X}\n'
    menu += f"""
    LDX #${len(flag) - 1:02X}
@flag_copy:
    LDA SelectedFlagTemplate,X
    STA ${flag_worker:04X},X
    DEX
    BPL @flag_copy
    LDX #${len(life_filter) - 1:02X}
@life_copy:
    LDA SelectedLifeTemplate,X
    STA ${life_worker:04X},X
    DEX
    BPL @life_copy
"""
    for name, address, payload in (
        ('Hud', 0x6041, hud), ('Bonus', 0x7E80, bonus), ('ExtraBonus', 0x7DE6, bonus_extra),
    ):
        menu += f"""
    LDX #${len(payload) - 1:02X}
@copy_{name}:
    LDA Selected{name}Template,X
    STA ${address:04X},X
    DEX
    CPX #$FF
    BNE @copy_{name}
"""
    menu += """
    LDA #$03
    STA $7EBF
    LDA #$00
    STA $62D1
    STA $62E3
    LDX #$07
@respawn_clear:
    STA $62D2,X
    DEX
    BPL @respawn_clear
"""
    # Bind controller-ordered destinations once per party. The renderer
    # still reads the native character's own score/coin values.
    menu += f"""
    LDX #$00
@port_map:
    LDY $7FFA,X
    CPY #$04
    BCS @next_port
    TXA
    STA ${hud_labels['PortIdentity']:04X},Y
@next_port:
    INX
    CPX #$04
    BNE @port_map
    LDA $076F
    CMP #$02
    LDA #$7A
    BCC @timer
    LDA #$7B
@timer:
    STA ${hud_labels['StatusAddressA']+5:04X}
    STA ${hud_labels['StatusAddressB']+5:04X}
"""
    for slot in range(4):
        address = hud_labels['StatusAddressA' if slot < 2 else 'StatusAddressB'] + (slot % 2) + 1
        menu += f"""
    LDY ${0x7FFA + slot:04X}
    LDA #$00
    CPY #$04
    BCS @absent{slot}
    LDA $076F
    CMP #$02
    BCS @compact{slot}
    LDA NativeScoreTargets,Y
    STA ${address:04X}
    LDA NativeCoinTargets,Y
    JMP @coin{slot}
@compact{slot}:
    LDA CompactScoreTargets,Y
    STA ${address:04X}
    LDA CompactCoinTargets,Y
    JMP @coin{slot}
@absent{slot}:
    STA ${address:04X}
@coin{slot}:
    STA ${address+2:04X}
"""
    menu += """
    RTS
NativeScoreTargets:
    .db $43,$63
NativeCoinTargets:
    .db $4D,$6D
CompactScoreTargets:
    .db $42,$50,$62,$70
CompactCoinTargets:
    .db $4C,$58,$6C,$78
"""
    for name, payload in (('Hud', hud), ('Bonus', bonus), ('ExtraBonus', bonus_extra)):
        menu += f'Selected{name}Template:\n'
        for start in range(0, len(payload), 16):
            menu += '.db ' + ','.join(f'${byte:02X}' for byte in payload[start:start + 16]) + '\n'
    menu += """
SelectedLifeTemplate:
"""
    for start in range(0, len(life_filter), 16):
        menu += '.db ' + ','.join(f'${byte:02X}' for byte in life_filter[start:start + 16]) + '\n'
    menu += """
SelectedFlagTemplate:
"""
    for start in range(0, len(flag), 16):
        menu += '.db ' + ','.join(f'${byte:02X}' for byte in flag[start:start + 16]) + '\n'
    menu += 'SelectedPortTemplate:\n'
    for start in range(0, len(publication), 16):
        menu += '.db ' + ','.join(f'${byte:02X}' for byte in publication[start:start + 16]) + '\n'

    bank = assemble_code('selector', menu)
    # The native fixed-bank life renderer reads the two extra icon records
    # from $8FE0 in its current low bank. Share that linked table here.
    life_icons = 0xFE0
    if len(bank) > life_icons:
        raise ValueError('Character selection overlaps the life-screen icon table.')
    native_icons = 16 + 4 * bank_size + life_icons
    bank = bank.ljust(life_icons, b'\xff') + rom[native_icons:native_icons + 32]

    title_hook = bytes(rom[16 + 4 * bank_size + 0x60:16 + 4 * bank_size + 0x63])
    if title_hook[0] != 0x4c:
        raise ValueError('Expected a title launch jump.')
    init_game = int.from_bytes(title_hook[1:], 'little')
    bridge_address = 0xD5D2
    bridge = assemble_code('selector-bridge', f"""
.org ${bridge_address:04X}
    CLC
    BCC @enter
    JSR ${life_draw:04X}
    SEC
@enter:
    LDA #$04
    STA $8000
    JSR $8000
    PHA
    LDA #$02
    STA $8000
    PLA
    BEQ @return
    TAX
    LDA $076D
    STA $2000
    DEX
    BNE @cancel
    JMP ${init_game:04X}
@cancel:
    LDA #$00
    STA $E3
@return:
    RTS
""")
    if len(bridge) > 44:
        raise ValueError('Selector bridge exceeds its native-bank reservation.')
    replace(6, bridge_address, bytes([255]) * len(bridge), bridge)
    replace(4, 0x8060, title_hook, b'\x4c' + bridge_address.to_bytes(2, 'little'))
    for address in (0x851D, 0x8712):
        replace(4, address, life_hook, b'\x20' + (bridge_address + 3).to_bytes(2, 'little'))
    replace(4, 0x8522, bytes.fromhex('205386'), b'\x20' + life_worker.to_bytes(2, 'little'))

    # The old serial loop is superseded by FastReadFourScore in release 1.
    legacy_reader = bytes.fromhex(
        'a2018e1640ca8e1640e88601ad16406a2600ad17406a260190f2'
        'a2018603ad16406a2602ad17406a260390f2'
        'a2018605ad16406a2604ad17406a260590f2'
    )
    route = assemble_code('selector-route', f"""
.org $8E00
    LDA $E2
    BEQ @native
    JMP ${pad_worker:04X}
@native:
    JMP $8E3E
""")
    if len(route) > len(legacy_reader):
        raise ValueError('Controller routing exceeds the retired serial loop.')
    replace(0, 0x8E00, legacy_reader, route.ljust(len(legacy_reader), b'\xea'))
    serial_tail = bytes.fromhex('a2014c3e8e')
    serial_offset = rom.find(serial_tail, 16 + 0x1000, 16 + bank_size)
    if serial_offset < 0 or rom.find(serial_tail, serial_offset + 1, 16 + bank_size) >= 0:
        raise ValueError('Expected exactly one fast controller-reader tail.')
    rom[serial_offset + 3:serial_offset + 5] = bytes.fromhex('00 8e')

    fixed_start = 16 + 7 * bank_size
    original_lives = bytes.fromhex(
        'a9028d5a07ae6f07bd62fb8d5b07bd66fb8dae018dc401'
        'bd6afb8daf018dc5014ce780ff020202ffff0202ffffff02'
    )
    life_offset = rom.find(original_lives, fixed_start, fixed_start + bank_size)
    if life_offset < 0:
        raise ValueError('Expected the original active-slot initializer.')
    life_address = 0xE000 + life_offset - fixed_start
    lives = assemble_code('selector-lives', f"""
.org ${life_address:04X}
    LDX #$01
@actor:
    LDY $7FFA,X
    LDA SelectedLives,Y
    STA $075A,X
    LDY $7FFC,X
    LDA SelectedLives,Y
    STA $01AE,X
    STA $01C4,X
    DEX
    BPL @actor
    JMP $80E7
SelectedLives:
    .db $02,$02,$02,$02,$FF
""")
    if len(lives) > len(original_lives):
        raise ValueError('Selected lives exceed the native initializer reservation.')
    replace(7, life_address, original_lives, lives.ljust(len(original_lives), b'\xea'))

    # The previous selector's shorter initializer freed $FB61..$FB6D.
    # Use it to dispatch status packets without changing title behaviour.
    status_gate = assemble_code('selector-status-gate', f"""
.org $FB61
    PHA
    LDA $E2
    BEQ @native
    PLA
    JMP ${hud_labels['SelectedStatusNumbers']:04X}
@native:
    PLA
    JMP $FC30
""")
    replace(7, 0xFB61, b'\xea' * 13, status_gate)
    replace(4, 0x8D3A, bytes.fromhex('4c30fc'), bytes.fromhex('4c61fb'))
    # The selected dispatcher binds the final address before the native
    # decimal producer. The latter no longer infers display order from a
    # character's simulation pair, and no post-packet relocation is needed.
    number_gate = assemble_code('ordered-number-address', f"""
.org $CB73
    LDA $E2
    BEQ $CB98
    JMP ${hud_labels['StatusDestination']:04X}
""")
    old_address_worker = bytes.fromhex(
        'a5e2c901d01fad6f07c9029018b99ccbc000f010c00ab00c48adc801c94468900338e92060'
    )
    replace(3, 0xCB73, old_address_worker,
            number_gate.ljust(len(old_address_worker), b'\xea'))
    # Reuse the unused seven bytes after the native palette adapter. The
    # title bypasses the resident filter, which is installed on selection.
    native_hud_gate = assemble_code('selector-native-hud-gate', f"""
.org $8D72
    LDA $E2
    BEQ $8D87
    JMP ${hud_labels['FilterNativeHud']:04X}
""")
    replace(4, 0x8D72, b'\x00' * 7, native_hud_gate)
    # Save one byte in the life packet dispatch to fit the header-filter
    # call while retaining the title and intermission packet terminator.
    native_header = assemble_code('selector-native-header', """
.org $FBC5
    CPY #$28
    BNE @finish
    LDA $076F
    LSR A
    BEQ @finish
    LDX #$00
    JSR $FBF9
    LDA $076F
    CMP #$03
    BCC @finish
    LDX #$01
    JSR $FBF9
@finish:
    JSR $8D72
    STA $0301,Y
    JMP $867E
""")
    replace(7, 0xFBC5, bytes.fromhex('c028d018ad6f07c9029011a20020f9fbad6f07c9039005a20120f9fba9009901034c7e86'), native_header)
    replace(7, 0xFBB9, bytes.fromhex('3026'), bytes.fromhex('3025'))
    replace(7, 0xFBBD, bytes.fromhex('9022'), bytes.fromhex('9021'))
    compact_header = assemble_code('selector-compact-header', f"""
.org $C985
    LDA $E4
    CLC
    ADC #$01
    STA $0319,Y
    LDA $075C
    ADC #$01
    STA $031B,Y
    LDA $E2
    BEQ @title
    JMP ${hud_labels['FilterCompactHud']:04X}
@title:
    LDA $076F
    LSR A
    BCS $C9AD
    LDX #$0C
    LDA #$24
@blank:
    STA $032F,Y
    INY
    DEX
    BNE @blank
""")
    replace(3, 0xC985, bytes.fromhex('a5e4186901991903ad5c07186901991b03ad6f07c903b0109838e905a8a20ca924993403c8cad0f9'), compact_header)
    timer_cold = assemble_code('selector-timer-cold', f"""
.org $B69E
    JMP ${hud_labels['SelectedTimerFallback']:04X}
    LDA $0461
    BNE $B6B9
    BEQ $B710
    NOP
""")
    replace(5, 0xB69E, bytes.fromhex('c902d06ead6104d012f067'), timer_cold)
    # Death state $0B must use the native actor loop, which omits solid
    # terrain contact during the falling death animation. The resident
    # extra-pair fast path otherwise lands a timed-out actor on the floor.
    # fall through to the original SEC/RTS native-dispatch return.
    replace(3, 0xD2AC, bytes.fromhex('f002'), bytes.fromhex('eaea'))
    replace(6, 0xD3AA, bytes.fromhex('a9058d3901ad6104f006a509290185eea00ba5eef002a01120888d'),
            bytes.fromhex('4c807e').ljust(0xD3C5 - 0xD3AA, b'\xea'))

    replace(5, 0xB7CE, bytes.fromhex('a201201ab8'),
            b'\x4c' + flag_worker.to_bytes(2, 'little') + b'\xea\xea')
    exit_check = bytes.fromhex('b5c3c9ae900ead2307f009a92085fca9008d2307')
    exit_labels = {}
    exit_bridge = assemble_code('selector-exit-and-pipe', f"""
.org $B1A0
    JMP ${flag_labels['SelectedExitScroll']:04X}
; The vertical-pipe handler is called in the currently mapped pair.
; The shared pair flag may still describe the other two actors.
PipePairParticipants:
    LDY #$00
    LDA $075A
    ORA $075B
    BMI @ready
    INY
@ready:
    TYA
    RTS
.pad $B1B4,$EA
""", exit_labels)
    replace(5, 0xB1A0, exit_check, exit_bridge)
    replace(7, 0xE139, bytes.fromhex('ac6104'),
            b'\x20' + exit_labels['PipePairParticipants'].to_bytes(2, 'little'))

    # Cold room adapters run in the otherwise empty PRG bank 9. The
    # original callers remain mapped at $8000/$A000, and the bridges restore
    # the native bank before the ordinary frame resumes.
    def room_bridge(name, origin, expected, returns=False):
        code = assemble_code(name, f"""
.org ${origin:04X}
    LDA #$09
    STA $C000
    JSR ${room_labels[name]:04X}
    LDA #$06
    STA $C000
    {'RTS' if returns else ''}
""")
        if len(code) > len(expected):
            raise ValueError(f'Room bridge {name} exceeds native span')
        return code.ljust(len(expected), b'\xea')

    # Native placement called the shared vine initializer once per actor.
    # Preserve the individual climbing pose and initialize the object once.
    spawn_site = bytes.fromhex('a2002086bda9f085cfa205a00020e9b8')
    replace(4, 0x8F99, spawn_site, room_bridge('SpawnSharedVine', 0x8F99, spawn_site))
    entrance_site = bytes.fromhex('8d1607ad6104f0038ad0098d58078d52078d530760')
    # AF4E is also the native wait/return target from earlier branches.
    entrance_bridge = room_bridge('FinishSharedEntrance', 0xAF3A, entrance_site, True)
    replace(5, 0xAF3A, entrance_site, entrance_bridge[:-1] + bytes((0x60,)))
    exit_site = bytes.fromhex('ad6104f019a908c50cd004c50df013a901c50cd0d4c50dd0d0a9088d5807a002d043a5a725a8c90490bfa9008d5807a9039d5207d035')
    replace(5, 0xB078, exit_site, room_bridge('SelectSharedRoomExit', 0xB078, exit_site, True))

    # Reuse the padding after the cold native room bridge for a flag-only
    # pose selector. The native vertical climb path remains available.
    flag_pose = assemble_code('flagpole-pose', (SOURCE_ROOT / 'flagpole_pose.asm').read_text(encoding='ascii'))
    if len(flag_pose) > 0xB0AE - 0xB086:
        raise ValueError('Flagpole pose adapter exceeds the room bridge padding.')
    replace(5, 0xB086, b'\xea' * len(flag_pose), flag_pose)
    climb_site = bytes.fromhex('a005b556f0de20f1f24ccdf2')
    replace(7, 0xF2A2, climb_site, bytes.fromhex('4c86b0').ljust(len(climb_site), b'\xea'))

    # Map flag-only markers before the native sprite renderer consumes
    # its original climb geometry. The normal mapper is cycle-identical.
    bind_source = f"FlagPoseAttributes = ${hud_labels['FlagPoseAttributes']:04X}\n"
    bind_source += (SOURCE_ROOT / 'flag_pose_bind.asm').read_text(encoding='ascii')
    bind_labels = {}
    bind = assemble_code('flag-pose-bind', bind_source, bind_labels)
    if bind_labels['NormalPose'] != 0xF7C4 or bind_labels['RemapBaseBank'] != 0xF7E7:
        raise ValueError('Unexpected flag mapper linkage.')
    replace(7, 0xF7AA, bytes.fromhex('a50429fc09028504'),
        bytes.fromhex('bd9a07d0032078c4'))
    replace(7, 0xF7B7, bytes.fromhex(
        'bd5d044a4a4ac91a9002a9178500b5e5c902d010bd1107f004a91a8500'
        'a50018691a8500a500187de7f79dc60160b0c00848'), bind)

    # Intermission portraits use the neutral palette. Keep the native
    # form-dependent palette writer (and its cache) for active gameplay.
    portrait_palette = assemble_code('portrait-palette',
        (SOURCE_ROOT / 'portrait_palette.asm').read_text(encoding='ascii'))
    if len(portrait_palette) > 0x12:
        raise ValueError('Portrait palette adapter exceeds Bank 1 reservation.')
    replace(1, 0xC93E, b'\xff' * len(portrait_palette), portrait_palette)
    replace(1, 0xDDA1, bytes.fromhex('adc801'), bytes.fromhex('4c3ec9'))

    # The low-origin descending allocator recycles the same OAM window
    # for each enemy. Enable the existing ascending path in world 4-1.
    # Branch only from the rejected non-fire path: the ordinary fire
    # path and the high-origin path retain exactly their original timing.
    direction = assemble_code('spiny-oam-direction',
                              (SOURCE_ROOT / 'spiny_display.asm').read_text(encoding='ascii'))
    if len(direction) > 0x1B:
        raise ValueError('Spiny OAM direction helper exceeds its ROM reservation')
    replace(3, 0xD675, b'\xff' * len(direction), direction)
    replace(3, 0xC5FC, b'\x00' * 3, bytes.fromhex('4c 75 d6'))
    replace(3, 0xC61C, bytes.fromhex('90 0f'), bytes.fromhex('90 de'))
    replace(3, 0xC629, bytes.fromhex('90 02'), bytes.fromhex('90 d1'))

    # The bank-0 boot loader installs a tiny cold-service gate even for
    # title/demo frames. All normal actor/timer work keeps its native entry.
    tick = assemble_code('respawn-tick', f"""
.org $7D40
    LDA $62D1
    BEQ @native
    LDA #$09
    STA $C000
    JSR ${room_labels['ServiceLocalRespawns']:04X}
    JSR $7D58
    BCC @native
    JMP $8FCB
@native:
    JMP $89F9
.pad $7D58,$EA
    PHP
    PHA
    JSR $F5E8
    PLA
    PLP
    RTS
""")
    boot = assemble_code('respawn-boot', f"""
.org $CE0A
    JSR $CD26
    LDX #${len(tick)-1:02X}
@copy:
    LDA TickPayload,X
    STA $7D40,X
    DEX
    BPL @copy
    LDA #$00
    STA $62D1
    RTS
TickPayload:
    .db {','.join(f'${b:02X}' for b in tick)}
""")
    if len(boot) > 52:
        raise ValueError('Individual respawn boot exceeds reclaimed span.')
    replace(0, 0xCE0A, b'\xea' * len(boot), boot)
    replace(0, 0xD0A5, bytes.fromhex('2026cd'), bytes.fromhex('200ace'))
    # The existing HUD cadence runs once per eight game updates; waiting
    # actors use the same cadence instead of adding a per-frame poll.
    replace(5, 0xAD43, bytes.fromhex('20f989'), bytes.fromhex('20407d'))
    # Cold bridge from the currently mapped pair. Preserve A for the
    # original native fallback, including the pit's threshold logic.
    bridge = assemble_code('respawn-death-gate', f"""
.org $B5F4
    LDY #$09
    STY $C000
    JMP ${room_labels['LocalDeathDispatch']:04X}
""")
    replace(5, 0xB5F4, b'\xea' * len(bridge), bridge)
    replace(5, 0xBE32, b'\xea' * 8, bytes.fromhex('a0068c00c04cf7af'))
    replace(6, 0xDAA7, bytes.fromhex('a0ff84dfc88c6a07'),
            bytes.fromhex('48a9014cf4b5eaea'))
    replace(5, 0xAFED, bytes.fromhex('a2018e2307a0048407ca'),
            bytes.fromhex('48a9024cf4b5eaeaeaea'))

    # Extra-pair enemy injury has its own cold kill route. Keep the
    # original shrink path and restore bank 1 before returning to it.
    physical_kill = bytes.fromhex('a90185fca900997801a9fc997a01a90b')
    replace(1, 0xDFDD, physical_kill,
            bytes.fromhex('98aaa9034cf4b5').ljust(len(physical_kill), b'\xea'))
    replace(7, 0xF2A5, b'\xea' * 9,
            bytes.fromhex('8d00c0a9001860eaea'))

    # Before the native collective life charge, mark every living actor
    # on TIME UP and restore already-charged waiting actors exactly once.
    death_prologue = bytes.fromhex('ad6f07f009a5e2c901d00320afd5')
    checkpoint_return = assemble_code('respawn-checkpoint-return', """
.org $D4ED
    LDA $076F
    BEQ @native
    LDA $E2
    CMP #$01
    BNE @native
    JSR $D5AF
@native:
    JMP $D50E
""")
    replace(3, 0xD4ED, b'\xff' * len(checkpoint_return), checkpoint_return)
    replace(3, 0xD500, death_prologue,
            bytes.fromhex('a9044cf4b5').ljust(len(death_prologue), b'\xea'))

    # Keep each existing selector unchanged, including bank 7. The VRC6
    # fixed window maps the last 8 KiB bank, which receives the same bytes.
    prg_end = 16 + 8 * bank_size
    fixed = rom[prg_end - bank_size:prg_end]
    extension = bank.ljust(bank_size, b'\xff') + room.ljust(6 * bank_size, b'\xff') + fixed
    rom[4] = 8
    rom[prg_end:prg_end] = extension
    return rom
