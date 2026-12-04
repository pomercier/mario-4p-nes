"""Unroll the native 26-byte nametable column transfer, preserving PPU writes."""


def worker_assembly():
    # All 26 scenery rows remain native. Extra HUD lives above row four.
    lines = ['.org $D500', 'FastVRAMColumn:',
             'LDA $01', 'CMP #$03', 'BEQ VRAMRamColumn',
             'JMP VRAMGenericColumn', 'VRAMRamColumn:', 'LDX $00']
    # Entry is always at Y=2, just past the three-byte packet header.
    # Absolute indexed reads retain the carry into the next RAM page.
    for i in range(26):
        lines += [f'LDA ${0x0303+i:04X},X', 'STA $2007']
    lines += ['LDY #$1C', 'LDX #$00', 'RTS', 'VRAMGenericColumn:']
    for i in range(26):
        if i==2:lines += ['VRAMRemainingRows:']
        lines += ['INY', 'LDA ($00),Y', 'STA $2007']
    lines += ['LDX #$00', 'RTS']
    return '\n'.join(lines) + '\n'


def dispatcher_assembly(gate):
    return f'''.org $8D8C
VRAMColumnDispatcher:
    CPX #$1A
    BNE VRAMNativeBytes
    ; Sources in the switched window, including a crossing from $BFxx,
    ; retain the native loop while PRG bank 6 remains selected.
    LDA $01
    CMP #$BF
    BCC VRAMUseColumn
    CMP #$E0
    BCC VRAMNativeBytes
VRAMUseColumn:
    JMP ${gate:04X}
VRAMNativeBytes:
    INY
    LDA ($00),Y
    STA $2007
    DEX
    BNE VRAMNativeBytes
    JMP $8CFF
'''
