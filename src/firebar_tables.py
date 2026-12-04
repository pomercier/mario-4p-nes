"""Prepare the two firebar amplitude tables from the local native data."""


def segment_dispatch(direct_emit=False):
    """Specialize each radius while keeping the live segment index in $ED."""
    if direct_emit:
        lines = ["    BCC FirebarSegment4"]
        for radius in range(10, -1, -1):
            offset = radius * 32
            lines.extend([f"FirebarSegment{radius}:", "    LDX $EF",
                          f"    LDA FirebarXAmplitude+${offset:03X},X", "    STA $01",
                          f"    LDA FirebarYAmplitude+${offset:03X},X", "    JSR DrawFirebarSegment"])
        return "\n".join(lines + ["    LDA #$FF", "    STA $ED", "    LDX $0B", "    RTS", ""])
    lines = ["    LDY #$04", "    STY $ED", "    BCC FirebarSegment4",
             "    LDY #$0A", "    STY $ED"]
    for radius in range(10, -1, -1):
        offset = radius * 32
        lines.extend([f"FirebarSegment{radius}:", "    LDX $EF",
                      f"    LDA FirebarXAmplitude+${offset:03X},X", "    STA $01",
                      f"    LDA FirebarYAmplitude+${offset:03X},X", "    JSR FirebarEmitAmplitude"])
    return "\n".join(lines + ["    LDX $0B", "    RTS", "FirebarEmitAmplitude:",
                             "    STA $02", "    JSR DrawFirebarSegment", "    DEC $ED", "    RTS", ""])


def draw_only_seg_assembly():
    """Emit FirebarDO_Seg in the free 78-byte Bank-3 slot $D8B2..$D8FF right before $D900."""
    return "\n".join([
        ".org $D8B2",
        "FirebarDO_Seg:",
        "    STA $02",
        "    TYA",
        "    CLC",
        "    ADC $EB",
        "    TAY",
        "    LDA $01",
        "    BMI @do_left",
        "    CLC",
        "    ADC $03AE",
        "    STA $0203,Y",
        "    STA $06",
        "    BCS @do_hide",
        "    BCC @do_chky",
        "@do_left:",
        "    CLC",
        "    ADC $03AE",
        "    STA $0203,Y",
        "    STA $06",
        "    BCS @do_chky",
        "@do_hide:",
        "    LDA #$F8",
        "    BNE @do_sty",
        "@do_chky:",
        "    LDA $03B9",
        "    CMP #$F8",
        "    BEQ @do_sty",
        "    LDA $02",
        "    CLC",
        "    ADC $03B9",
        "@do_sty:",
        "    STA $0200,Y",
        "    STA $07",
        "    LDA $0153",
        "    STA $0201,Y",
        "    LDA $0154",
        "    STA $0202,Y",
        "    RTS",
        "FirebarActiveOAM:",
        "    JSR FirebarBatchOAM",
        "    LDA #$04",
        "    STA $EB",
        "    RTS",
        "",
    ])


def draw_only_assembly():
    """Emit unrolled zero-collision batched-OAM firebar renderer in $DE00..$DEFF."""
    lines = [".org $DE00"]
    for radius in range(10, -1, -1):
        offset = radius * 32
        lines.extend([
            f"FirebarDO_{radius}:",
            f"    LDA FirebarXAmplitude+${offset:03X},X",
            "    STA $01",
            f"    LDA FirebarYAmplitude+${offset:03X},X",
            "    JSR FirebarDO_Seg",
        ])
    lines.extend([
        "FirebarDO_Done:",
        "    LDA #$04",
        "    STA $EB",
        "    LDA #$FF",
        "    STA $ED",
        "    LDX $0B",
        "    RTS",
        "FirebarBatchOAM:",
        "    LDY #$00",
        "    LDA $16,X",
        "    CMP #$1F",
        "    BCC @bo_len",
        "    INY",
        "@bo_len:",
        "    STY $ED",
        "    LDA $074D",
        "    BIT $6240",
        "    BVC @bo_back",
        "    CMP FirebarBO_Fwd,Y",
        "    BCS @bo_wrap",
        "    TAX",
        "    CLC",
        "    ADC FirebarBO_Tot,Y",
        "    STA $074D",
        "    LDA #$04",
        "    BNE @bo_ok",
        "@bo_back:",
        "    CMP FirebarBO_Bck,Y",
        "    BCC @bo_wrap",
        "    SEC",
        "    SBC FirebarBO_Tot,Y",
        "    STA $074D",
        "    CLC",
        "    ADC FirebarBO_Adj,Y",
        "    TAX",
        "    LDA #$FC",
        "@bo_ok:",
        "    STA FirebarOamStep",
        "    STA $EB",
        "    STX FirebarOamY",
        "    TXA",
        "    TAY",
        "    CLC",
        "    RTS",
        "@bo_wrap:",
        "    LDA #$00",
        "    STA FirebarOamStep",
        "    JSR $83A4",
        "    SEC",
        "    RTS",
        "FirebarDrawOnly:",
        "    JSR FirebarBatchOAM",
        "    BCS @do_wrap",
        "    LDA $03B9",
        "    STA $0200,Y",
        "    LDA $0153",
        "    STA $0201,Y",
        "    LDA $0154",
        "    STA $0202,Y",
        "    LDA $03AE",
        "    STA $0203,Y",
        "    LDX $EF",
        "    LDA $ED",
        "    BNE @go_long",
        "    JMP FirebarDO_4",
        "@go_long:",
        "    JMP FirebarDO_10",
        "@do_wrap:",
        "    JMP FirebarActivePivot",
        "",
    ])
    return "\n".join(lines)


def assembly(rom, signed=False, draw_only=False):
    bank = 16 + 6 * 8192 - 0xC000
    amplitudes = rom[bank + 0xCD5B:bank + 0xCDBE]
    directions = rom[bank + 0xCDBE:bank + 0xCDC2]
    radii = rom[bank + 0xCDC2:bank + 0xCDCD]
    if tuple(radii) != tuple(range(0, len(amplitudes), 9)):
        raise ValueError("Unexpected native firebar amplitude layout")
    if signed and max(amplitudes) > 88:
        raise ValueError("Signed firebar clipping requires amplitudes of at most 88")

    def axis(shift, direction_bit):
        values = []
        for radius in radii:
            for phase in range(32):
                half = (phase + shift) & 15
                magnitude = amplitudes[radius + min(half, 16 - half)]
                if signed and not directions[phase // 8] & direction_bit:
                    magnitude = -magnitude & 0xFF
                values.append(magnitude)
        return values

    def bytes_assembly(values):
        return "".join("    .db " + ",".join(f"${value:02X}" for value in values[start:start+16])
                       + "\n" for start in range(0, len(values), 16))

    if draw_only:
        tables = (
            "FirebarBO_Tot: .db $18,$30\n"
            "FirebarBO_Fwd: .db $E8,$D0\n"
            "FirebarBO_Bck: .db $9C,$B4\n"
            "FirebarBO_Adj: .db $14,$2C\n"
        )
        return (tables + ".org $DB40\nFirebarXAmplitude:\n" + bytes_assembly(axis(0, 1))
                + ".org $DCA0\nFirebarYAmplitude:\n" + bytes_assembly(axis(8, 2))
                + draw_only_assembly())
    return ("FirebarDirectionBits:\n" + bytes_assembly(directions)
            + ".org $DB20\nFirebarXAmplitude:\n" + bytes_assembly(axis(0, 1))
            + ".org $DD00\nFirebarYAmplitude:\n" + bytes_assembly(axis(8, 2)))
