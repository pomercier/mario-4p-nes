"""Compile CHR variants and select per-frame layouts from the native OAM tiles."""
from character_graphics import ACTION, pose, tiles
from flag_graphics import flag_pose

# Template tiles are used by the character renderer. All physical layouts
# are aligned to eight tiles, so the row/column index survives relocation.
LAYOUTS = (
    ('toad', 2, 8, (0xB0, 0xA0, 0x80, 0xB8)),
    ('peach', 3, 72, (0xC0, 0xC8, 0xD0, 0xF0)),
)
MEASURED_LAYOUTS = (
    ('toad', 2, 8, (0x88, 0x80, 0xA0, 0xB0)),
    ('peach', 3, 72, (0xC0, 0xC8, 0xD0, 0xE0)),
)
CHR_START = 16 + 65536
PORTRAIT_BANKS = (0xFE, 0xFF)


def compile_layouts(rom, retain_layout=False, layouts=LAYOUTS, fast_dispatch=False,
                    resident_usage=False):
    rom.extend(bytes(128 * 1024))
    rom[5] = 32
    logical_pose = [0] * 128
    bank_starts = []
    next_bank = 8
    for character, page, logical_base, destinations in layouts:
        variants = {}
        # Native form 2 is always super-sized. Small walk/swim/climb/skid/
        # jump indices 12..21 can only originate from F2F1 when form==0.
        # Retain fire-small dead/idle (22/23) for scripted morph/death states.
        # Alias impossible form/pose combinations to neutral small art.
        patterns = [
            tiles(pose(character, action, 12 <= index <= 23,
                       fire and not 12 <= index <= 21))
            for fire in (False, True) for index, action in enumerate(ACTION)
        ]
        patterns.append(tiles(pose(character, 'throw', False, True)))
        for logical, pattern in enumerate(patterns, logical_base):
            logical_pose[logical] = variants.setdefault(pattern, len(variants))
        # Six independent flag-only poses use unused logical IDs. Each
        # receives all four collision-safe physical layout variants.
        flag_base = logical_base - 8
        for form in range(3):
            for phase in range(2):
                pattern = tiles(flag_pose(character, form, phase))
                logical_pose[flag_base + 2*form + phase] = variants.setdefault(pattern, len(variants))
        starts = []
        original = bytes(rom[CHR_START+page*1024:CHR_START+(page+1)*1024])
        for destination in destinations:
            starts.append(next_bank)
            offset = (destination & 0x3F) * 16
            for pattern in variants:
                start = CHR_START + next_bank * 1024
                rom[start:start+1024] = original
                rom[start+offset:start+offset+128] = pattern
                next_bank += 1
        bank_starts.append(starts)
    if next_bank > PORTRAIT_BANKS[0]:
        raise ValueError("CHR layouts overlap the two reserved portrait banks")
    for (character, page, _, destinations), bank in zip(layouts, PORTRAIT_BANKS):
        original = rom[CHR_START+page*1024:CHR_START+(page+1)*1024]
        start = CHR_START + bank*1024
        offset = (destinations[0] & 63)*16
        rom[start:start+1024] = original
        rom[start+offset:start+offset+128] = tiles(pose(character, "idle", True))
    return (generate(logical_pose, bank_starts, retain_layout, layouts, fast_dispatch, resident_usage),
            range(bank_starts[1][0], next_bank))


def table(name, values):
    return [name+':']+['.db '+','.join(f'${v:02X}' for v in values[i:i+16])
                       for i in range(0,len(values),16)]


def scan_target(cursor, ascending):
    if ascending:
        if cursor == 0 or cursor >= 0xFE:
            return 'AscScanFC'
        if cursor < 0x88:
            return 'StoreLayoutMask'
        return f'AscScan{(cursor & 0xFC)-4:02X}'
    if cursor == 0:
        return 'StoreLayoutMask'
    return f'DescScan{max(cursor & 0xFC,0x84):02X}'


def generate(logical_pose, bank_starts, retain_layout=False, layouts=LAYOUTS, fast_dispatch=False,
             resident_usage=False):
    used = [0] * 256
    for player, (_, _, _, destinations) in enumerate(layouts):
        for layout, start in enumerate(destinations):
            for tile in range(start, start+8):
                used[tile] = 1 << (4*player+layout)
    lines = ['.org $CC00', 'SelectCharacterCHR:',
             # Intermission OAM has fixed portrait tile numbers. Never let
             # the normal gameplay layout resolver rewrite or rebind them.
             'LDA $E3', 'CMP #$01', 'BNE NormalCharacterCHR',
             'LDA $073C', 'CMP #$07', 'BNE NormalCharacterCHR',
             'LDA #$FE', 'STA $6241', 'LDA #$FF', 'STA $6242', 'RTS',
             'NormalCharacterCHR:', 'LDA $076F', 'CMP #$02',
             'BCS CharacterLayoutActive', 'LDA #$02', 'STA $6241', 'LDA #$03',
             'STA $6242', 'RTS', 'CharacterLayoutActive:', 'LDA #$00',
             'STA $00', 'STA $6243']
    # The NMI just cleared either the prefix (descending allocation)
    # or the suffix (ascending allocation). Use the exact same cursor to
    # omit that interval, without relying on an inventory of enemy types.
    if fast_dispatch:
        # Two separate tables use the unmodified cursor for the hot range,
        # with dedicated exits for the empty and fully occupied sentinels.
        lines += ['LDY $0201', 'LDA LayoutUsage,Y', 'STA $00', 'LDX $074D',
                  'BIT $6240', 'BVS DirectAscending',
                  'CPX #$84', 'BCC DirectDescendingLow',
                  'LDA DirectDescHigh-$84,X', 'PHA', 'LDA DirectDescLow-$84,X',
                  'PHA', 'LDA $00', 'RTS',
                  'DirectDescendingLow:', 'TXA', 'BNE DirectDescendingAll',
                  'JMP LayoutScanFinished', 'DirectDescendingAll:', 'LDA $00',
                  'JMP DescScan84', 'DirectAscending:',
                  'CPX #$84', 'BCC DirectAscendingLow',
                  'LDA DirectAscHigh-$84,X', 'PHA', 'LDA DirectAscLow-$84,X',
                  'PHA', 'LDA $00', 'RTS',
                  'DirectAscendingLow:', 'TXA', 'BEQ DirectAscendingAll',
                  'JMP LayoutScanFinished', 'DirectAscendingAll:', 'LDA $00',
                  'JMP AscScanFC']
    else:
        lines += ['LDY $0201', 'LDA LayoutUsage,Y', 'STA $00',
              'LDA $074D', 'LDX #$00', 'CMP #$84', 'BCC LayoutScanAligned',
              'SEC', 'SBC #$84', 'LSR A', 'LSR A', 'TAX',
              'LayoutScanAligned:', 'BIT $6240', 'BVS AscendingLayoutScan',
              'LDA $074D', 'BNE DescendingLayoutStart', 'JMP LayoutScanFinished', 'DescendingLayoutStart:',
              'LDA DescScanHigh,X', 'PHA', 'LDA DescScanLow,X', 'PHA',
              'LDA $00', 'RTS',
              'AscendingLayoutScan:', 'LDA $074D', 'BEQ FullLayoutScan',
              'CMP #$FE', 'BCC AscendingLayoutStart', 'FullLayoutScan:', 'LDX #$1F',
              'AscendingLayoutStart:', 'LDA AscScanHigh,X', 'PHA',
              'LDA AscScanLow,X', 'PHA', 'LDA $00', 'RTS']
    offsets = list(range(0x84,0x100,4))
    for name, order in (('Desc',offsets), ('Asc',offsets[::-1])):
        for offset in order:
            lines += [f'{name}Scan{offset:02X}:', f'LDY ${0x201+offset:04X}', 'ORA LayoutUsage,Y']
        if name=='Desc':
            lines += ['JMP StoreLayoutMask']
    lines += ['StoreLayoutMask:', 'STA $00', 'LayoutScanFinished:',
              'LDA $00', 'AND #$0F', 'CMP #$0F', 'BEQ PreciseLayoutCheck',
              'LDA $00', 'CMP #$F0', 'BCC SelectFreeLayouts',
              'PreciseLayoutCheck:', 'LDA #$00', 'STA $00', 'LDX #$84',
              'PreciseSprite:', 'LDA $0200,X', 'CMP #$EF', 'BCS PreciseNext',
              'LDY $0201,X', 'LDA LayoutUsage,Y', 'ORA $00', 'STA $00',
              'PreciseNext:', 'INX', 'INX', 'INX', 'INX', 'BNE PreciseSprite',
              'LDA $0200', 'CMP #$EF', 'BCS SelectFreeLayouts',
              'LDY $0201', 'LDA LayoutUsage,Y', 'ORA $00', 'STA $00',
              'SelectFreeLayouts:']
    if retain_layout:
        # The normal path keeps both current bands when neither is occupied.
        # Their bank offsets are stable across animations and player forms.
        # Hidden stale entries are handled by the same precise retry as V33.
        insert = lines.index('LayoutScanFinished:')+1
        fast = ['LDA $00', 'AND $6248', 'BNE RetainedBandOccupied', 'BindRetainedPoses:']
        for player in range(2):
            fast += [f'LDX ${0x1C6+player:04X}', 'LDA PoseForBank,X', 'CLC',
                     f'ADC ${0x6249+player:04X}', f'STA ${0x6241+player:04X}']
        lines[insert:insert] = fast+['RTS', 'RetainedBandOccupied:']
        lines += ['LDA $6248', 'STA $02']
    for player in range(2):
        if retain_layout:
            nibble = 0xF0 if player else 0x0F
            lines += ['LDA $00', f'AND #${nibble:02X}', 'AND $02',
                      f'BEQ ActorReady{player}', 'LDA $00']
            if player:
                lines += ['LSR A']*4
            else:
                lines += ['AND #$0F']
            lines += ['TAX', 'LDY FirstFreeLayout,X', f'BPL LayoutFound{player}',
                      'INC $6243', 'LDY #$00', f'LayoutFound{player}:',
                      f'LDA LayoutBank{player},Y', f'STA ${0x6249+player:04X}',
                      'LDA $02', f'AND #${nibble ^ 0xFF:02X}',
                      f'ORA BandBit{player},Y', 'STA $02',
                      f'LDA LayoutTile{player},Y', f'CMP $624{6+player}',
                      f'BEQ ActorReady{player}', f'STA $624{6+player}', 'STA $01']
        else:
            lines += ['LDA $00']
            if player:
                lines += ['LSR A']*4
            else:
                lines += ['AND #$0F']
            lines += ['TAX', 'LDY FirstFreeLayout,X', f'BPL LayoutFound{player}',
                      'INC $6243', 'LDY #$00', f'LayoutFound{player}:',
                      f'LDX ${0x1C6+player:04X}', 'LDA PoseForBank,X', 'CLC',
                      f'ADC LayoutBank{player},Y', f'STA ${0x6241+player:04X}',
                      f'LDA LayoutTile{player},Y', f'CMP $624{6+player}',
                      f'BEQ ActorReady{player}', f'STA $624{6+player}', 'STA $01']
        # The expensive remap only runs on frames using an alternate band
        # or returning to the primary band. Preserve transparent padding.
        begin=0x44+player*32
        lines += [f'LDX #${begin:02X}', f'MoveNextTile{player}:',
                  'LDA $0200,X', 'CMP #$EF', f'BCS SkipMove{player}',
                  'LDA $0201,X', 'CMP #$FC', f'BEQ SkipMove{player}',
                  'AND #$07', 'ORA $01', 'STA $0201,X', f'SkipMove{player}:',
                  'INX', 'INX', 'INX', 'INX', f'CPX #${begin+32:02X}',
                  f'BNE MoveNextTile{player}', f'ActorReady{player}:']
    if retain_layout:
        lines += ['LDA $02', 'STA $6248', 'JMP BindRetainedPoses']
    lines += ['RTS', '.align $100']
    if resident_usage:
        if any(used[:128]):
            raise ValueError("The resident layout requires unused lower sprite tile bands")
        lines.insert(0, 'LayoutUsage = $7C00')
        lines += table('LayoutUsageUpper', used[128:])
    else:
        lines += table('LayoutUsage',used)
    lines += table('PoseForBank',logical_pose)
    lines += table('FirstFreeLayout',[next((i for i in range(4) if not mask&(1<<i)),255)
                                     for mask in range(16)])
    for player, (_,_,_,destinations) in enumerate(layouts):
        if retain_layout:
            lines += table(f'BandBit{player}',[1<<(4*player+i) for i in range(4)])
        lines += table(f'LayoutBank{player}',bank_starts[player])
        lines += table(f'LayoutTile{player}',destinations)
    for name, offsets in (('Desc',offsets), ('Asc',[None,*offsets])):
        for selector, label in (('>', 'High'), ('<', 'Low')):
            if fast_dispatch:
                lines += [f'Direct{name}{label}:']
                addresses = [scan_target(cursor,name=='Asc') for cursor in range(0x84,0x100)]
            else:
                lines += [f'{name}Scan{label}:']
                addresses = [f'{name}Scan{offset:02X}' if offset is not None else 'StoreLayoutMask'
                             for offset in offsets]
                if name == 'Desc':
                    addresses.append('StoreLayoutMask')
            lines += ['.db '+','.join(selector+'('+item+'-1)' for item in addresses[i:i+8])
                      for i in range(0,len(addresses),8)]
    return '\n'.join(lines)+'\n'
