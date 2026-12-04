"""Emit four-row player poses directly from the immutable sprite table."""

ENTRY = 0xCF9C
SMALL = 0xD8C9
SMALL_NATIVE = 0xCDC6
SMALL_CUSTOM = 0xD9C7
TALL = 0xD899
SMALL_ADVANCE = 0xDEE0
CUSTOM_C0_SCRATCH = 0xC8E9
TALL_NATIVE = 0xC49D
TALL_CUSTOM = 0xDFA3


def segments(native_tiles, row_symbols):
    # Every pose processed here has either zero, one or two leading FC rows.
    # The remaining rows are opaque, with the same marker in both columns.
    # Pose C8 and above and partial native draws go through the row renderer.
    if len(native_tiles) != 0xC8:
        raise ValueError('Incomplete native player tile table')
    for offset in range(0, 0xC8, 8):
        blank = 4 if 0x60 <= offset < 0xC0 else 2 if offset in (0x50, 0xC0) else 0
        tiles = native_tiles[offset:offset + 8]
        if tiles[:blank] != bytes([0xFC]) * blank or 0xFC in tiles[blank:]:
            raise ValueError(f'Unexpected transparent row in pose {offset:02X}')

    entry = """
    LDX $EE
    LDA $03AD
    STA $05
    LDA $03B8
    STA $02
    LDA $013A,X
    STA $03
    JSR $F79D
    LDY $EB
    LDA $045D,X
    TAX
    AND #$07
    BNE UseRowRenderer
    CPX #$C8
    BCS UseRowRenderer
    CPY #$E1
    BCS UseRowRenderer
    CPX #$C0
    BNE PrepareFields
    LDA $01C8
    CMP #$44
    BCC PrepareFields
    ; The general custom C0 path carries into the second tile on wrap.
    LDA $06
    CMP #$FA
    BCS UseRowRenderer
PrepareFields:
    LDA $05
    CLC
    ADC #$08
    STA $01
    LDA $03
    AND #$02
    BEQ FacingReady
    LDA $04
    ORA #$40
    STA $04
FacingReady:
    LDA #$00
    STA $07
    CPX #$C0
    BEQ Tall
    CPX #$60
    BCC Tall
    JMP Small
Tall:
    JMP TallEntry
UseRowRenderer:
    LDA #$04
    STA $07
    JMP $C500
"""
    small = """
    LDA #$F8
    STA $0200,Y
    STA $0204,Y
    STA $0208,Y
    STA $020C,Y
    LDA #$FC
    STA $0201,Y
    STA $0205,Y
    STA $0209,Y
    STA $020D,Y
    LDA $02
    CLC
    ADC #$10
    STA $0210,Y
    STA $0214,Y
    CLC
    ADC #$08
    STA $02
    JMP SmallAdvance
"""
    # Start at the first opaque row with the same X, Y and vertical scratch
    # as the V58 two-row tail. Its fixed epilogue handles the common fields.
    small_advance = """
    TXA
    CLC
    ADC #$04
    TAX
    TYA
    CLC
    ADC #$10
    TAY
    LDA $01C8
    CMP #$44
    BCS SmallCustom
    JMP SmallNative
SmallCustom:
    JMP SmallCustomTiles
"""
    tall = """
    CPX #$50
    BEQ TallBlank
    CPX #$C0
    BNE TallVisible
TallBlank:
    LDA #$FC
    STA $0201,Y
    STA $0205,Y
    LDA #$F8
    BNE TallStoreY
TallVisible:
    LDA $02
TallStoreY:
    STA $0200,Y
    STA $0204,Y
    LDA $02
    CLC
    ADC #$08
    STA $02
    LDA $01C8
    CMP #$44
    BCS TallCustom
    JMP TallNative
TallCustom:
    JMP TallCustomTiles
"""

    def native(rows, done):
        lines = ['LDA $03', 'AND #$02', 'BEQ FirstColumn', 'INX', 'FirstColumn:']
        for column in range(2):
            if column:
                lines += ['TXA', 'EOR #$01', 'TAX']
            for row in range(rows):
                lines += [f'LDA ${0xEFFB + 2 * row:04X},X',
                          f'STA ${0x0201 + 8 * row + 4 * column:04X},Y']
        lines += ['TXA', 'AND #$FE', 'TAX', f'JMP ${done:04X}']
        return '\n'.join(lines)

    def custom(rows, done):
        # For the full pose the native OAM origin is the actor's first row.
        # After the small prefix, V58's (Y - EB) / 4 - 4 is zero as well.
        lines = ['LDA $06', 'STA $00']
        for column in range(2):
            lines += ['LDA $03']
            if column:
                lines += ['EOR #$02']
            lines += ['LSR A', 'LSR A', 'LDA #$00', 'ADC $06']
            if rows == 4:
                lines += ['CPX #$50', f'BEQ Column{column}Tail',
                          'CPX #$C0', f'BEQ Column{column}Tail']
            lines += [f'STA ${0x0201 + 4 * column:04X},Y']
            if rows == 4:
                lines += [f'Column{column}Tail:']
            for row in range(1, rows):
                lines += ['CLC', 'ADC #$02', f'STA ${0x0201 + 8 * row + 4 * column:04X},Y']
        if rows == 4:
            lines += ['CPX #$C0', 'BNE CustomDone', 'JMP CustomC0Scratch', 'CustomDone:']
        lines += [f'JMP ${done:04X}']
        return '\n'.join(lines)

    # The general custom C0 path uses $00/$01 for the final tiles.
    # Reproduce those bytes and the terminating Z after the shared stores.
    custom_c0_scratch = f"""
    JSR ${row_symbols['Done4']:04X}
    LDA $06
    CLC
    ADC #$06
    STA $00
    CLC
    ADC #$01
    STA $01
    BIT $07
    RTS
"""
    constants = f"""
Small = ${SMALL:04X}
SmallAdvance = ${SMALL_ADVANCE:04X}
SmallNative = ${SMALL_NATIVE:04X}
SmallCustomTiles = ${SMALL_CUSTOM:04X}
TallEntry = ${TALL:04X}
TallNative = ${TALL_NATIVE:04X}
TallCustomTiles = ${TALL_CUSTOM:04X}
CustomC0Scratch = ${CUSTOM_C0_SCRATCH:04X}
"""
    done2, done4 = row_symbols['Done2'], row_symbols['Done4']
    code = {
        ENTRY: entry,
        SMALL: small,
        SMALL_ADVANCE: small_advance,
        SMALL_NATIVE: native(2, done2),
        SMALL_CUSTOM: custom(2, done2),
        TALL: tall,
        TALL_NATIVE: native(4, done4),
        TALL_CUSTOM: custom(4, done4),
        CUSTOM_C0_SCRATCH: custom_c0_scratch,
    }
    return {
        address: constants + f'.org ${address:04X}\n' + body.strip() + '\n'
        for address, body in code.items()
    }
