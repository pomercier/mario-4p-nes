"""Independent four-slot context for the second player pair in VRC6 WRAM."""
FIELDS=[base+i for base in (0x2C,0x45,0x5E,0x77,0x93,0xAF,0xCB,
                           0x408,0x421,0x441,0x142,0x492) for i in range(4)]
# Bounding boxes are temporary geometry rebuilt before each collision check.
# Horizontal fractions remain in the owner's storage. Only the generic X
# movement path reads or writes them; standard $40/$C0 velocities bypass it.
HORIZONTAL_FRACTIONS = range(0x408, 0x40C)


def fractional_motion_assembly():
    return """.org $C900
    LDA $6040
    BEQ NativeFractionalMotion
    LDA $0400,X
    PHA
    LDA $6014,X
    STA $0400,X
    JSR $BF3D
    LDA $0400,X
    STA $6014,X
    PLA
    STA $0400,X
    JMP $F5E8
NativeFractionalMotion:
    JSR $BF3D
    JMP $F5E8
"""
assert len(FIELDS)==48 and len(set(FIELDS))==48


def swap_assembly(player_source):
    lines=['.org $C000','SwapFireballContext:','LDA $6040','BNE FireballRestoreA',
           'LDA $6000','ORA $6001','ORA $6002','ORA $6003','BNE FireballEnterB',
           'LDA $0A','BEQ FireballEnterB',
           'LDA $0151','EOR #$FF','AND $E0','AND #$40','BNE FireballEnterB',
           'LDA $0152','EOR #$FF','AND $E1','AND #$40','BNE FireballEnterB',
           'CLC','RTS','FireballEnterB:','LDA #$01','STA $6040','JMP FireballSwapFields',
           'FireballRestoreA:','LDA #$00','STA $6040','FireballSwapFields:']
    for offset,native in enumerate(FIELDS):
        if native in HORIZONTAL_FRACTIONS:
            continue
        addr=f'${native:02X}' if native<256 else f'${native:04X}'
        lines += [f'LDA {addr}',f'LDY ${0x6000+offset:04X}',
                  f'STA ${0x6000+offset:04X}',f'STY {addr}']
    return '\n'.join(lines)+'\n    SEC\n    RTS\n'


def reset_assembly(retain_layout=False, spring_contacts=False, toad_layout=0xB0,
                   resident_player_boxes=False):
    source = '''.org $CD00
ClearFireballContext:
    ; All HUD layouts end after row 3, including title and attract mode.
    ; LDA/STA preserve the reset caller's coin-retention carry.
    LDA #$CC
    STA $F000
    LDA #$00
    LDX #$40
ClearFireballContextLoop:
    STA $6000,X
    DEX
    BPL ClearFireballContextLoop
    LDX #$07
ClearExtraPlayerContextLoop:
    STA $6204,X
    DEX
    BPL ClearExtraPlayerContextLoop
    LDX #$1D
ClearPriorityMetadata:
    STA $6210,X
    DEX
    BPL ClearPriorityMetadata
    LDX #$09
ClearExtraMovement:
    STA $6232,X
    DEX
    BPL ClearExtraMovement
    STA $623D
    STA $6243
    STA $6100
    STA $6101
    BCS KeepExtraPlayerCoins
    STA $6200
    STA $6201
    STA $6202
    STA $6203
    STA $01B0
    STA $01B1
KeepExtraPlayerCoins:
    LDA #$02
    STA $6241
    LDA #$03
    STA $6242
    LDA #$B0
    STA $6246
    LDA #$C0
    STA $6247
    LDA #$FF
    STA $6230
    STA $6231
    RTS
'''
    if spring_contacts:
        source = source.replace('    STA $6243\n','    STA $6243\n    STA $6270\n    STA $6271\n')
    if resident_player_boxes:
        from resident_player_boxes import BOX_BYTES, EXTRA_BOX_START, reset_selectors
        # The reset caller's Y persists. Keep it intact while initializing
        # the selector, then leave the native flag-setting epilogue alone.
        clear_boxes = ''.join(f'    STA ${addr:04X}\n' for addr in range(EXTRA_BOX_START, EXTRA_BOX_START + BOX_BYTES))
        source = source.replace('    STA $6101\n', '    STA $6101\n'+clear_boxes)
        source = source.replace('KeepExtraPlayerCoins:\n',
                                'KeepExtraPlayerCoins:\n    TYA\n    PHA\n'+reset_selectors()+'    PLA\n    TAY\n')
    if toad_layout!=0xB0:
        source = source.replace('    LDA #$B0\n    STA $6246',f'    LDA #${toad_layout:02X}\n    STA $6246')
    if retain_layout:
        source = source.replace('    LDA #$FF\n    STA $6230',
                                '    LDA #$11\n    STA $6248\n'
                                '    LDA #$08\n    STA $6249\n'
                                '    LDA #$88\n    STA $624A\n'
                                '    LDA #$FF\n    STA $6230')
    return source


def sparse_swap_assembly():
    """Prototype: load inactive projectile payload only for a possible new shot.

    The native step returns immediately for a zero projectile state. Its
    inactive payload can therefore stay in native RAM when no new B edge can
    activate the slot. State bytes always exchange. The live mask survives
    until restoration, including a projectile killed during the B step.
    Marker 1 retains the original full-swap fast path when all four are live;
    bit 7 marks the sparse path and bits 0..3 name loaded slot payloads.
    """
    serial = 0
    def pair(native, extra, full=False):
        nonlocal serial
        if native in HORIZONTAL_FRACTIONS:
            return []
        addr=f'${native:02X}' if native<256 else f'${native:04X}'
        ordinary=[f'LDA {addr}',f'LDY ${extra:04X}',
                  f'STA ${extra:04X}',f'STY {addr}']
        # These payload values are usually equal in the two contexts. An
        # equality check elides only stores that would leave the bytes equal.
        # State bytes retain their exact native NZ result for eligibility.
        equal_candidates = (0x45,0x77,0xAF,0x142,0x492)
        if full:
            # The full path never consumes the flags left by a state swap.
            equal_candidates += (0x2C,)
        if any(base <= native < base+4 for base in equal_candidates):
            label=f'EqualFireballPayload{serial}';serial+=1
            return [f'LDA {addr}',f'CMP ${extra:04X}',f'BEQ {label}',*ordinary[1:],f'{label}:']
        return ordinary

    lines=['.org $C000','SparseFireballContext:',
           'LDA $6040','BEQ SparseFireballEnterTest',
           'BPL SparseFireballFullRestoreGate','JMP SparseFireballRestore',
           'SparseFireballFullRestoreGate:','JMP FullFireballRestore',
           'SparseFireballEnterTest:']
    # All-live scenes use the straight-line swap without a sparse mask.
    lines += ['LDA $6000','BEQ SparseFireballEligibility']
    for slot in range(1,4):
        # Slot zero was nonzero: a partial mask is already eligible. Do not
        # scan all four states again just to rediscover an active projectile.
        lines += [f'LDA ${0x6000+slot:04X}','BEQ SparseFireballBegin']
    lines += ['LDA #$01','STA $6040','JMP FullFireballSwap',
              'SparseFireballEligibility:',
              'LDA $6001','ORA $6002','ORA $6003',
              'BNE SparseFireballBegin','LDA $0A','BEQ SparseFireballBegin',
              'LDA $E0','AND #$40','BEQ SparseNoFirstEdge',
              'LDA $0151','AND #$40','BEQ SparseFireballBegin','SparseNoFirstEdge:',
              'LDA $E1','AND #$40','BEQ SparseNoSecondEdge',
              'LDA $0152','AND #$40','BEQ SparseFireballBegin','SparseNoSecondEdge:',
              'CLC','RTS','SparseFireballBegin:','LDA #$80','STA $6040']
    for slot in range(4):
        lines += pair(FIELDS[slot],0x6000+slot)
        lines += [f'BNE SparseFireballLoad{slot}',
                  f'LDA ${0xE0+slot//2:02X}','AND #$40',f'BEQ SparseFireballNoEdge{slot}',
                  f'LDA ${0x151+slot//2:04X}','AND #$40',f'BEQ SparseFireballLoad{slot}',
                  f'SparseFireballNoEdge{slot}:',f'JMP SparseFireballSkip{slot}',
                  f'SparseFireballLoad{slot}:','LDA $6040',
                  f'ORA #${1<<slot:02X}','STA $6040']
        for offset in range(slot+4,len(FIELDS),4):
            lines += pair(FIELDS[offset],0x6000+offset)
        lines += [f'SparseFireballSkip{slot}:']
    lines += ['SEC','RTS','SparseFireballRestore:']
    for slot in range(4):
        lines += pair(FIELDS[slot],0x6000+slot)
        lines += ['LDA $6040',f'AND #${1<<slot:02X}',
                  f'BNE SparseFireballRestoring{slot}',f'JMP SparseFireballRestored{slot}',
                  f'SparseFireballRestoring{slot}:']
        for offset in range(slot+4,len(FIELDS),4):
            lines += pair(FIELDS[offset],0x6000+offset)
        lines += [f'SparseFireballRestored{slot}:']
    lines += ['LDA #$00','STA $6040','LDY $0495','SEC','RTS',
              'FullFireballRestore:','LDA #$00','STA $6040','FullFireballSwap:']
    for offset,native in enumerate(FIELDS):
        lines += pair(native,0x6000+offset,full=True)
    lines += ['LDY $0495','SEC','RTS']
    return '\n'.join(lines)+'\n'
