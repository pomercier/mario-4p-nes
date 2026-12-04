"""Generate a descending five-slot scan for resident projectile collisions."""


def native_batch_wrapper(origin, shared_entry, slow_resume, tail_draw=None):
    """Tiny Pair-A wrapper in Bank 2 sharing ScanSharedEntry / ScanSlowResume with Pair B."""
    ret_tail = f"    JMP ${tail_draw:04X}" if tail_draw is not None else "    RTS"
    return "\n".join([
        f".org ${origin:04X}",
        "ScanNativeBatchShot:",
        "    LDA ShotState,X",
        "    BEQ @ret",
        "    BPL @go",
        "@ret:",
        "    LDX $0B",
        ret_tail,
        "@go:",
        f"    JSR ${shared_entry:04X}",
        "    BCC @ret",
        "@hit:",
        "    LDX $0B",
        "    LDA #$80",
        "    STA ShotState,X",
        "    LDX $01",
        "    LDA $EE",
        "    STA $0157,X",
        "    LDA #$FF",
        "    STA $62A0",
        "    JSR ResidentEnemyHitEntry",
        f"    JSR ${slow_resume:04X}",
        "    BCS @hit",
        "    LDX $0B",
        ret_tail,
        "",
    ])


def assembly(masked=False, fast_reject=False, native_batch=False, late_slot=False,
             draw_tail=None):
    if fast_reject:
        # Compact-array non-wrapped X/Y box reject shared by ALL 8 fireballs (Pair A & Pair B).
        # WRAM scratch (disjoint from firebars $6280..$6295, bubbles $628D, and oracle $6000..$623F):
        #   $62A0: N-1 (0..4), $80 = 0 eligible enemies, $FF = uninitialized
        #   $62A1..$62A5: E_X1[k], $62A6..$62AA: E_Y1[k]
        #   $62AB..$62AF: E_X2[k], $62B0..$62B4: E_Y2[k]
        #   $62B5..$62B9: E_SLOT[k] (slot 0..4, bit 7 set if enemy box wraps -> exact $E5A3)
        #   $62BA..$62BD: sx1, sy1, sx2, sy2;  $62BE: temp k
        lines = [
            ".org $C925",
            "ScanResidentShot:",
            "    LDA ShotState,X",
            "    BEQ ScanReturn",
            "    BPL ScanRunPairB",
            "ScanReturn:",
            "    LDX $0B",
            "    RTS",
            "ScanRunPairB:",
            "    JSR ScanSharedEntry",
            "    BCC ScanReturn",
            "HitResidentEnemy:",
            "    LDX $0B",
            "    LDA #$80",
            "    STA ShotState,X",
            "    LDX $01",
            "    LDA $EE",
            "    STA $0157,X",
            "    LDA #$FF",
            "    STA $62A0",
            "    JSR ResidentEnemyHitEntry",
            "    JSR ScanSlowResume",
            "    BCS HitResidentEnemy",
            "    LDX $0B",
            "    RTS",
            "ScanSharedEntry:",
            "    LDY $FDE8,X",
            "    STY $06",
            "    LDA $62A0",
            "    BPL ScanReady",
            "    CMP #$80",
            "    BEQ ScanEndEarly",
            "    JSR PrepareCompactEnemies",
            "    LDY $06",
            "    LDA $62A0",
            "    BMI ScanEndEarly",
            "ScanReady:",
            "    LDA $04A0,Y",
            "    STA $62BA",
            "    LDA $04A2,Y",
            "    CMP $62BA",
            "    BCC ScanGoSlow",
            "    STA $62BC",
            "    LDA $04A1,Y",
            "    STA $62BB",
            "    LDA $04A3,Y",
            "    CMP $62BB",
            "    BCC ScanGoSlow",
            "    STA $62BD",
            "    LDX $62A0",
            "    LDY #$01",
            "ScanFastLoop:",
            "    STY $07",
            "    LDA $62AB,X",
            "    CMP $62BA",
            "    BCC ScanFastNext",
            "    LDA $62BC",
            "    CMP $62A1,X",
            "    BCC ScanFastNext",
            "    DEC $07",
            "    LDA $62B0,X",
            "    CMP $62BB",
            "    BCC ScanFastNext",
            "    LDA $62BD",
            "    CMP $62A6,X",
            "    BCC ScanFastNext",
            "    LDA $62B5,X",
            "    BMI ScanWrappedEnemy",
            "    STA $01",
            "    SEC",
            "    RTS",
            "ScanWrappedEnemy:",
            "    STX $62BE",
            "    AND #$07",
            "    STA $01",
            "    TAX",
            "    LDA $FDE2,X",
            "    TAX",
            "    LDY $06",
            "    JSR $E5A3",
            "    BCS ScanSlowHit",
            "    LDX $62BE",
            "    LDY #$01",
            "ScanFastNext:",
            "    DEX",
            "    BPL ScanFastLoop",
            "ScanEndEarly:",
            "ScanEnd:",
            "    LDX #$FF",
            "    STX $01",
            "    CLC",
            "    RTS",
            "ScanGoSlow:",
            "    JMP ScanSlowEntry",
            "ScanSlowEntry:",
            "    LDX #$04",
            "ScanSlowLoop:",
            "    STX $01",
            "    JSR CheckEnemyEligible",
            "    BCS ScanSlowNext",
            "    LDA $FDE2,X",
            "    TAX",
            "    LDY $06",
            "    JSR $E5A3",
            "    BCS ScanSlowHit",
            "ScanSlowResume:",
            "ScanSlowNext:",
            "    LDX $01",
            "    DEX",
            "    BPL ScanSlowLoop",
            "    BMI ScanEnd",
            "ScanSlowHit:",
            "    RTS",
            "CheckEnemyEligible:",
            "    LDA $0F,X",
            "    BEQ CheckEnemySkip",
            "    LDA $26,X",
            "    AND #$20",
            "    BNE CheckEnemySkip",
            "    LDA $16,X",
            "    CMP #$24",
            "    BCC CheckEnemyGoomba",
            "    CMP #$2B",
            "    BCC CheckEnemySkip",
            "CheckEnemyGoomba:",
            "    CMP #$06",
            "    BNE CheckEnemyVis",
            "    LDA $26,X",
            "    CMP #$02",
            "    BCS CheckEnemySkip",
            "CheckEnemyVis:",
            "    LDA $03D9,X",
            "    BNE CheckEnemySkip",
            "    CLC",
            "    RTS",
            "CheckEnemySkip:",
            "    SEC",
            "    RTS",
            "PrepareCompactEnemies:",
            "    LDX #$00",
            "    STX $62BE",
            "PrepSlotLoop:",
            "    JSR CheckEnemyEligible",
            "    BCS PrepNextSlot",
            "    LDY $FDE2,X",
            "    TXA",
            "    LDX $62BE",
            "    STA $62B5,X",
            "    LDA $04A0,Y",
            "    STA $62A1,X",
            "    LDA $04A2,Y",
            "    CMP $62A1,X",
            "    BCC PrepWrapped",
            "    STA $62AB,X",
            "    LDA $04A1,Y",
            "    STA $62A6,X",
            "    LDA $04A3,Y",
            "    CMP $62A6,X",
            "    BCC PrepWrapped",
            "    STA $62B0,X",
            "    BCS PrepIncK",
            "PrepWrapped:",
            "    LDA #$00",
            "    STA $62A1,X",
            "    STA $62A6,X",
            "    LDA #$FF",
            "    STA $62AB,X",
            "    STA $62B0,X",
            "    LDA $62B5,X",
            "    ORA #$80",
            "    STA $62B5,X",
            "PrepIncK:",
            "    LDY $62B5,X",
            "    INX",
            "    STX $62BE",
            "    TYA",
            "    AND #$07",
            "    TAX",
            "PrepNextSlot:",
            "    INX",
            "    CPX #$05",
            "    BCC PrepSlotLoop",
            "    LDX $62BE",
            "    DEX",
            "    BPL PrepStoreN",
            "    LDX #$80",
            "PrepStoreN:",
            "    STX $62A0",
            "    RTS",
        ]
        return "\n".join(lines) + "\n"
    lines = [
        ".org $C925",
        "ScanResidentShot:",
        "    LDA ShotState,X",
        "    BEQ ScanReturn",
        "    BPL ScanBegin",
        "ScanReturn:",
        *([f"    JMP ${draw_tail:04X}"] if draw_tail is not None else
          ["    LDX $0B", "    RTS"]),
        "ScanBegin:",
        "    LDY $FDE8,X",
        "    STY $06",
    ]
    if masked:
        lines.extend(("    LDA $628A", "    BPL ScanSlot4",
                      "    JSR PrepareEnemyMask", "    LDY $06"))
    for slot in reversed(range(5)):
        advance = f"ScanSlot{slot - 1}" if slot else "ScanEnd"
        lines.append(f"ScanSlot{slot}:")
        if masked:
            lines.extend(("    LDA $628A", f"    AND #${1 << slot:02X}", f"    BEQ {advance}"))
        else:
            lines.extend([
                f"    LDA ${0x0F + slot:02X}",
                f"    BEQ {advance}",
                f"    LDA ${0x26 + slot:02X}",
                "    AND #$20",
                f"    BNE {advance}",
                f"    LDA ${0x16 + slot:02X}",
                "    CMP #$24",
                f"    BCC ScanKind{slot}",
                "    CMP #$2B",
                f"    BCC {advance}",
                f"ScanKind{slot}:",
                "    CMP #$06",
                f"    BNE ScanVisibility{slot}",
                f"    LDA ${0x26 + slot:02X}",
                "    CMP #$02",
                f"    BCS {advance}",
                f"ScanVisibility{slot}:",
                f"    LDA ${0x03D9 + slot:04X}",
                f"    BNE {advance}",
            ])
        slot_write = [f"    LDX #${slot:02X}", "    STX $01"]
        if not late_slot:
            lines.extend(slot_write)
        lines.extend([
            f"    LDX #${8 + 4 * slot:02X}",
            "    JSR $E5A3",
            f"    BCC ScanRestore{slot}",
        ])
        if late_slot:
            # The overlap routine does not read $01. Only a hit needs the
            # slot published before calling the handler.
            lines.extend(slot_write)
        lines.extend([
            "    JMP HitResidentEnemy" if masked else "    JSR HitResidentEnemy",
            f"ScanRestore{slot}:",
        ])
        if slot or draw_tail is None:
            lines.append("    LDY $06")
    lines.extend([
        "ScanEnd:",
        "    LDX #$FF",
        "    STX $01",
        *([f"    JMP ${draw_tail:04X}"] if draw_tail is not None else
          ["    LDX $0B", "    RTS"]),
        "HitResidentEnemy:",
        "    LDX $0B",
        "    LDA #$80",
        "    STA ShotState,X",
        "    LDX $01",
        "    LDA $EE",
        "    STA $0157,X",
    ])
    if masked:
        lines.extend("""
    LDA #$FF
    STA $628A
    JSR ResidentEnemyHitEntry
    JMP RestoreCursor

PrepareEnemyMask:
    LDA #$00
    STA $628A
    LDX #$04
PrepareMaskSlot:
    LDA $0F,X
    BEQ PrepareMaskNext
    LDA $26,X
    AND #$20
    BNE PrepareMaskNext
    LDA $16,X
    CMP #$24
    BCC PrepareMaskGoomba
    CMP #$2B
    BCC PrepareMaskNext
PrepareMaskGoomba:
    CMP #$06
    BNE PrepareMaskVisibility
    LDA $26,X
    CMP #$02
    BCS PrepareMaskNext
PrepareMaskVisibility:
    LDA $03D9,X
    BNE PrepareMaskNext
    LDA $628A
    ORA MaskBits,X
    STA $628A
PrepareMaskNext:
    DEX
    BPL PrepareMaskSlot
    RTS
MaskBits:
    .db $01,$02,$04,$08,$10
""".strip("\n").splitlines())
    else:
        lines.append("    JMP ResidentEnemyHitEntry")
    return "\n".join(lines) + "\n"
