"""Generate Bank-0 WRAM loader and unified zero-bank-switch player renderer."""

WRAM_BASE = 0x6400
BANK0_LOADER = 0xD512
BANK0_PAYLOAD = 0xD560


def loader_assembly(payload_len, bank2_pages=0, before_first_blank=None):
    pages = (payload_len + 255) // 256
    if BANK0_PAYLOAD + pages * 256 > 0xE000:
        raise ValueError(f"WRAM payload ({payload_len}B, {pages} pages) exceeds Bank 0 space")
    lines = [
        f".org ${BANK0_LOADER:04X}",
        "LoadWRAMCode:",
        "    LDX #$00",
        "@copy:",
    ]
    for p in range(pages):
        src = BANK0_PAYLOAD + p * 256
        dst = WRAM_BASE + p * 256
        lines.append(f"    LDA ${src:04X},X")
        lines.append(f"    STA ${dst:04X},X")
    lines.extend(["    INX", "    BNE @copy"])
    if before_first_blank is not None:
        lines.append(f"    JSR ${before_first_blank:04X}")
    lines.extend([
        "@wait_vbl:",
        "    LDA $2002",
        "    BPL @wait_vbl",
    ])
    if bank2_pages > 0:
        lines.append("    JMP $6406")
    else:
        lines.append("    RTS")
    return "\n".join(lines) + "\n", pages


PAIRB_MAP = {
    "$01C8,X": "$01CA,X",
    "$075A,X": "$01AE,X",
    "$0798,X": "$01B6,X",
    "$070B,X": "$01A4,X",
    "$0C,X": "$0170,X",
    "$A7,X": "$0180,X",
    "$C3,X": "$0182,X",
    "$8B,X": "$017E,X",
    "$6F,X": "$017C,X",
    "$03D0,X": "$018E,X",
    "$24,X": "$0176,X",
    "$014F,X": "$0188,X",
    "$045B,X": "$0194,X",
    "$E0,X": "$01CC,X",
    "$3D,X": "$0178,X",
    "$06F9,X": "$019E,X",
    "$1C,X": "$0174,X",
    "$013A,X": "$0186,X",
    "$E5,X": "$0184,X",
    "$06C9,X": "$6204,X",
    "$0774,X": "$6206,X",
    "$045D,X": "$0196,X",
    "$0772,X": "$01B2,X",
    "$06C7,X": "$019A,X",
    "$0711,X": "$01AA,X",
    "$03C3,X": "$018C,X",
}


def _map_pairb(lines):
    out = []
    for ln in lines:
        for old, new in PAIRB_MAP.items():
            if old in ln:
                ln = ln.replace(old, new)
        out.append(ln)
    return out


def _emit_player_drawer(label, custom, physical_b=False, has_cold_clip=False):
    """Emit a self-contained fast player drawer for Pair A (native) or Pair B (custom)."""
    pfx = f"{label}_"
    clip_tgt = (pfx + "clip_geom") if (physical_b and has_cold_clip) else (pfx + "fallback")
    if physical_b:
        fb_block = (
            [
                pfx + "clip_geom:",
                "    LDA #$03",
                "    STA $C000",
                "    JSR ColdPairBClipDraw",
                "    LDA #$06",
                "    STA $C000",
                "    LDX $EE",
                "    LDY $EB",
                "    BCS " + pfx + "fallback",
                "    BCC " + pfx + "geom_ok",
            ]
            if has_cold_clip
            else []
        ) + [
            pfx + "fallback:",
            "    JSR SwapPairsEntry",
            "    LDA #$01",
            "    STA $C000",
            "    LDX $EE",
            "    JSR $F0E0",
            "    LDA #$06",
            "    STA $C000",
            "    JMP SwapPairsEntry",
        ]
    else:
        fb_block = [
            pfx + "fallback:",
            "    LDA #$01",
            "    STA $C000",
            "    JSR $F0E0",
            "    LDA #$06",
            "    STA $C000",
            "    RTS",
        ]
    lines = [
        f"{label}:",
        "    LDY $01C8,X",
        "    LDA $075A,X",
        "    BPL " + pfx + "alive",
        "    JMP $F0CF",
        pfx + "alive:",
        "    STX $EE",
        "    STY $EB",
        "    LDA $A7,X",
        "    CMP #$01",
        "    BNE " + clip_tgt,
        "    LDA $C3,X",
        "    CMP #$E0",
        "    BCS " + clip_tgt,
        "    STA $03B8",
        "    LDA $8B,X",
        "    SEC",
        "    SBC $071C",
        "    STA $03AD",
        "    LDA $6F,X",
        "    SBC $071A",
        "    BNE " + clip_tgt,
        "    CPY #$E1",
        "    BCS " + pfx + "fallback",
        "    LDA $03AD",
        "    BEQ " + pfx + "mask_left",
        "    CMP #$E8",
        "    BCC " + pfx + "mask_zero",
        "    CMP #$F0",
        "    BCS " + clip_tgt,
        "    LDA #$01",
        "    BNE " + pfx + "mask_store",
        pfx + "mask_left:",
        "    LDA #$08",
        "    BNE " + pfx + "mask_store",
        pfx + "mask_zero:",
        "    LDA #$00",
        pfx + "mask_store:",
        "    STA $03D0,X",
        pfx + "geom_ok:",
        # Exact native $F0F4..$F0FC injury blinking (no fallback, zero SwapPairs!)
        "    LDA $0798,X",
        "    BEQ " + pfx + "no_blink",
        "    LDA $09",
        "    LSR A",
        "    BCC " + pfx + "no_blink",
        "    JMP $F0CF",
        pfx + "no_blink:",
        "    LDA $0C,X",
        "    CMP #$0B",
    ] + (
        [
            "    BNE " + pfx + "not_dead",
            "    LDA #$B0",
            "    JMP " + pfx + "pose_computed",
            pfx + "not_dead:",
        ]
        if (physical_b and has_cold_clip)
        else ["    BEQ " + pfx + "fallback"]
    ) + [
        "    LDA $070B,X",
    ] + (["    BEQ " + pfx + "no_chg_sz", "    JMP " + pfx + "chg_sz", pfx + "no_chg_sz:"] if physical_b else ["    BNE " + pfx + "fallback"]) + [
        "    LDA $24,X",
        "    BEQ " + pfx + "ground",
        "    CMP #$02",
        "    BEQ " + pfx + "fall",
        "    CMP #$01",
        "    BNE " + pfx + "fallback",
        # State 1: jump or swim
        "    LDA $014F,X",
        "    BNE " + pfx + "swim",
        "    LDY #$06",
        "    LDA $045B,X",
        "    BNE " + pfx + "static_pose",
        "    LDY #$00",
        "    BEQ " + pfx + "static_pose",
    ] + fb_block + [
        pfx + "ground:",
        "    LDY #$06",
        "    LDA $045B,X",
        "    BNE " + pfx + "static_pose",
        "    LDY #$02",
        "    LDA $E0,X",
        "    AND #$03",
        "    ORA $3D,X",
        "    BEQ " + pfx + "static_pose",
        "    LDA $06F9,X",
        "    CMP #$09",
        "    BCC " + pfx + "walk",
        "    LDA $1C,X",
        "    AND $013A,X",
        "    BNE " + pfx + "walk",
        "    INY",                 # Y = 3 (skidding)
        pfx + "static_pose:",
        "    LDA $E5,X",
        "    BNE " + pfx + "static_tall",
        "    TYA",
        "    ORA #$08",
        "    TAY",
        pfx + "static_tall:",
        "    LDA #$00",
        "    STA $06C9,X",
        "    LDA $EFEB,Y",
        "    JMP " + pfx + "pose_computed",
        pfx + "fall:",
        "    LDY #$04",
        "    LDA $E5,X",
        "    BNE " + pfx + "anim_no_adv",
        "    LDY #$0C",
        "    BNE " + pfx + "anim_no_adv",
        pfx + "swim:",
        "    LDY #$01",
        "    LDA $E5,X",
        "    BNE " + pfx + "swim_chk",
        "    LDY #$09",
        pfx + "swim_chk:",
        "    LDA $0774,X",
        "    ORA $06C9,X",
        "    BNE " + pfx + "anim_3",
        "    LDA $E0,X",
        "    BMI " + pfx + "anim_3",
        pfx + "anim_no_adv:",
        "    LDA $06C9,X",
        "    ASL A",
        "    ASL A",
        "    ASL A",
        "    ADC $EFEB,Y",
        "    JMP " + pfx + "pose_computed",
        pfx + "walk:",
        "    LDY #$04",
        "    LDA $E5,X",
        "    BNE " + pfx + "anim_3",
        "    LDY #$0C",
        pfx + "anim_3:",
        "    LDA $06C9,X",
        "    ASL A",
        "    ASL A",
        "    ASL A",
        "    ADC $EFEB,Y",
        "    STA $045D,X",
        "    LDA $0772,X",
        "    BNE " + pfx + "pose_stored",
        "    LDA $06C7,X",
        "    STA $0772,X",
        "    LDY $06C9,X",
        "    INY",
        "    CPY #$03",
        "    BCC " + pfx + "store_anim",
        "    LDY #$00",
        pfx + "store_anim:",
        "    TYA",
        "    STA $06C9,X",
        "    LDA $045D,X",
        "    JMP " + pfx + "pose_stored",
        pfx + "pose_computed:",
        "    STA $045D,X",
        pfx + "pose_stored:",
        # Fireball throw check ($F157-$F18F). A holds $045D,X, X = $EE.
        "    LDA $0711,X",
        "    BEQ " + pfx + "draw_normal",
        "    CMP $0772,X",
        "    LDA #$00",
        "    STA $0711,X",
        "    BCC " + pfx + "draw_normal",
        "    LDA $0772,X",
        "    STA $0711,X",
        "    LDA $E0,X",
        "    AND #$03",
        "    ORA $3D,X",
        "    BEQ " + pfx + "throw_stat",
        # Throw while walking! If somehow small ($E5,X == 0), use native fallback.
        "    LDA $E5,X",
        "    BEQ " + pfx + "fallback_post",
        "    LDA $045D,X",
        "    STA $07",             # save walk pose for row 3 (native)
        "    LDA #$58",
        "    STA $045D,X",
    ]
    if custom:
        # For Toad & Peach, throw-while-walking produces identical OAM & CHR bank
        # to tall opaque pose $58 (since walk_pose < $60 or == $C8 has opaque row 3).
        lines.append("    JMP " + pfx + "tall_opaque")
    else:
        lines.append("    JMP " + pfx + "throw_walk_native")

    lines.extend([
        pfx + "fallback_post:",
        # $045D/$06C9/$0772/$0711 already updated; run native $F174+ isn't needed if we
        # just guard before? Actually small players can't throw unless damaged on same tick.
        # Draw via native $F174? Easier: only reached on hurt-mid-throw; emit $F174 sequence in Bank 1!
        "    LDA #$01",
        "    STA $C000",
        "    LDA $045D,X",
        "    PHA",
        "    LDA #$58",
        "    STA $045D,X",
        "    LDA #$03",
        "    JSR $F20E",
        "    INC $07",
        "    PLA",
        "    CLC",
        "    ADC #$06",
        "    JSR $F238",
        "    JSR $F790",
        "    LDA #$06",
        "    STA $C000",
        "    JMP " + pfx + "swim_foot",
        pfx + "throw_stat:",
        "    LDA #$58",
        "    STA $045D,X",
        "    JMP " + pfx + "tall_opaque",
        pfx + "draw_normal:",
        "    LDA $045D,X",
        "    CMP #$60",
        "    BCC " + pfx + "check_50",
        "    CMP #$C0",
        "    BCS " + pfx + "ge_c0",
        "    JMP " + pfx + "small_pose",
        pfx + "ge_c0:",
        "    CMP #$C8",
        "    BEQ " + pfx + "tall_opaque",
        "    JMP " + pfx + "fallback",
        pfx + "check_50:",
        "    CMP #$50",
        "    BNE " + pfx + "tall_opaque",
        "    JMP " + pfx + "fallback",
        # Fall through into tall_opaque!
        pfx + "tall_opaque:",
    ])

    def emit_attr_and_bank(extra_custom_bank=True):
        if custom and extra_custom_bank:
            return ["    JSR DrawPlayerB_AttrBank"]
        out = []
        if custom:
            out.extend([
                "    LDA $03C3,X",
                "    AND #$FC",
                "    ORA #$02",
            ])
        else:
            out.append("    LDA $03C3,X")
        lbl_f = pfx + "attr_r_" + str(len(lines))
        out.extend([
            "    STA $04",
            "    LDA $013A,X",
            "    AND #$02",
            "    BEQ " + lbl_f,
            "    LDA $04",
            "    ORA #$40",
            "    STA $04",
            lbl_f + ":",
            "    LDA $04",
            "    LDY $EB",
        ])
        return out

    # === TALL OPAQUE (4 rows, all visible: $00..$48, $58, $C8) ===
    lines.extend(emit_attr_and_bank())
    lines.extend([
        # A = attr, Y = $EB, X = $EE
        "    STA $0202,Y",
        "    STA $0206,Y",
        "    STA $020A,Y",
        "    STA $020E,Y",
        "    STA $0212,Y",
        "    STA $0216,Y",
        "    STA $021A,Y",
        "    STA $021E,Y",
    ])
    if not custom:
        # Mirror rows 2 and 3 if pose == $C8 ($F35F falls through to $F363)
        lines.extend([
            "    LDA $045D,X",
            "    CMP #$C8",
            "    BNE " + pfx + "to_no_mirror",
            "    LDA $04",
            "    AND #$3F",
            "    STA $0212,Y",
            "    STA $021A,Y",
            "    ORA #$40",
            "    STA $0216,Y",
            "    STA $021E,Y",
            pfx + "to_no_mirror:",
        ])
    lines.append("    JSR WriteTallOAMXY")
    if custom:
        lines.extend([
            "    LDA $013A,X",
            "    AND #$02",
            "    BNE " + pfx + "to_tiles_l",
            "    LDA $6246,X",
            "    STA $0201,Y",
            "    CLC",
            "    ADC #$01",
            "    STA $0205,Y",
            "    ADC #$01",
            "    STA $0209,Y",
            "    ADC #$01",
            "    STA $020D,Y",
            "    ADC #$01",
            "    STA $0211,Y",
            "    ADC #$01",
            "    STA $0215,Y",
            "    ADC #$01",
            "    STA $0219,Y",
            "    ADC #$01",
            "    STA $021D,Y",
            "    JMP " + pfx + "swim_foot",
            pfx + "to_tiles_l:",
            "    LDA $6246,X",
            "    STA $0205,Y",
            "    CLC",
            "    ADC #$01",
            "    STA $0201,Y",
            "    ADC #$01",
            "    STA $020D,Y",
            "    ADC #$01",
            "    STA $0209,Y",
            "    ADC #$01",
            "    STA $0215,Y",
            "    ADC #$01",
            "    STA $0211,Y",
            "    ADC #$01",
            "    STA $021D,Y",
            "    ADC #$01",
            "    STA $0219,Y",
            "    JMP " + pfx + "swim_foot",
        ])
    else:
        lines.extend([
            "    LDA $013A,X",
            "    AND #$02",
            "    BNE " + pfx + "to_tiles_l",
            "    LDA $045D,X",
            "    TAX",
        ])
        for i in range(8):
            lines.append(f"    LDA ${0xEFFB + i:04X},X")
            lines.append(f"    STA ${0x0201 + 4 * i:04X},Y")
        lines.extend([
            "    JMP " + pfx + "swim_foot",
            pfx + "to_tiles_l:",
            "    LDA $045D,X",
            "    TAX",
        ])
        for row in range(4):
            lines.append(f"    LDA ${0xEFFB + 2 * row:04X},X")
            lines.append(f"    STA ${0x0205 + 8 * row:04X},Y")
            lines.append(f"    LDA ${0xEFFB + 2 * row + 1:04X},X")
            lines.append(f"    STA ${0x0201 + 8 * row:04X},Y")
        lines.append("    JMP " + pfx + "swim_foot")

        # === THROW WHILE WALKING (NATIVE MARIO/LUIGI): 3 rows $58 + 1 row walk_pose+6 ===
        lines.append(pfx + "throw_walk_native:")
        lines.extend(emit_attr_and_bank(extra_custom_bank=False))
        lines.extend([
            "    STA $0202,Y",
            "    STA $0206,Y",
            "    STA $020A,Y",
            "    STA $020E,Y",
            "    STA $0212,Y",
            "    STA $0216,Y",
            "    STA $021A,Y",
            "    STA $021E,Y",
            "    JSR WriteTallOAMXY",
            "    LDA $013A,X",
            "    AND #$02",
            "    BNE " + pfx + "tw_left",
            "    LDA #$08",
            "    STA $0201,Y",
            "    LDA #$09",
            "    STA $0205,Y",
            "    LDA #$28",
            "    STA $0209,Y",
            "    LDA #$29",
            "    STA $020D,Y",
            "    LDA #$2A",
            "    STA $0211,Y",
            "    LDA #$2B",
            "    STA $0215,Y",
            "    LDX $07",
            "    LDA $F001,X",     # $EFFB + 6
            "    STA $0219,Y",
            "    LDA $F002,X",     # $EFFB + 7
            "    STA $021D,Y",
            "    JMP " + pfx + "swim_foot",
            pfx + "tw_left:",
            "    LDA #$08",
            "    STA $0205,Y",
            "    LDA #$09",
            "    STA $0201,Y",
            "    LDA #$28",
            "    STA $020D,Y",
            "    LDA #$29",
            "    STA $0209,Y",
            "    LDA #$2A",
            "    STA $0215,Y",
            "    LDA #$2B",
            "    STA $0211,Y",
            "    LDX $07",
            "    LDA $F001,X",
            "    STA $021D,Y",
            "    LDA $F002,X",
            "    STA $0219,Y",
            "    JMP " + pfx + "swim_foot",
        ])

    # === SMALL POSES ($60..$B8): rows 0 & 1 blank, rows 2 & 3 visible ===
    lines.append(pfx + "small_pose:")
    lines.extend(emit_attr_and_bank())
    lines.extend([
        "    STA $0212,Y",
        "    STA $0216,Y",
        "    STA $021A,Y",
        "    STA $021E,Y",
    ])
    if not custom:
        lines.extend([
            "    LDA $045D,X",
            "    CMP #$B8",
            "    BNE " + pfx + "sm_no_mirror",
            "    LDA $04",
            "    AND #$3F",
            "    STA $021A,Y",
            "    ORA #$40",
            "    STA $021E,Y",
            pfx + "sm_no_mirror:",
        ])
    lines.append("    JSR WriteSmallOAMXY")
    if custom:
        lines.extend([
            "    LDA $013A,X",
            "    AND #$02",
            "    BNE " + pfx + "sm_tiles_l",
            "    LDA $6246,X",
            "    STA $0211,Y",
            "    CLC",
            "    ADC #$01",
            "    STA $0215,Y",
            "    ADC #$01",
            "    STA $0219,Y",
            "    ADC #$01",
            "    STA $021D,Y",
            "    JMP " + pfx + "swim_foot",
            pfx + "sm_tiles_l:",
            "    LDA $6246,X",
            "    STA $0215,Y",
            "    CLC",
            "    ADC #$01",
            "    STA $0211,Y",
            "    ADC #$01",
            "    STA $021D,Y",
            "    ADC #$01",
            "    STA $0219,Y",
        ])
    else:
        lines.extend([
            "    LDA $013A,X",
            "    AND #$02",
            "    BNE " + pfx + "sm_tiles_l",
            "    LDA $045D,X",
            "    TAX",
        ])
        for i in range(4, 8):
            lines.append(f"    LDA ${0xEFFB + i:04X},X")
            lines.append(f"    STA ${0x0201 + 4 * i:04X},Y")
        lines.extend([
            "    JMP " + pfx + "swim_foot",
            pfx + "sm_tiles_l:",
            "    LDA $045D,X",
            "    TAX",
        ])
        for row in range(2, 4):
            lines.append(f"    LDA ${0xEFFB + 2 * row:04X},X")
            lines.append(f"    STA ${0x0205 + 8 * row:04X},Y")
            lines.append(f"    LDA ${0xEFFB + 2 * row + 1:04X},X")
            lines.append(f"    STA ${0x0201 + 8 * row:04X},Y")

    # === SWIMMING KICKING FOOT TILE OVERRIDE ($F115-$F145) ===
    lines.extend([
        pfx + "swim_foot:",
        "    LDX $EE",
        "    LDA $014F,X",
        "    BEQ " + pfx + "done",
        *(
            ["    LDA $0C,X", "    CMP #$0B", "    BEQ " + pfx + "done"]
            if (physical_b and has_cold_clip)
            else []
        ),
        "    LDA $24,X",
        "    BEQ " + pfx + "done",
        "    LDA $09",
        "    AND #$04",
        "    BNE " + pfx + "done",
        "    LDY $EB",
        "    LDA $013A,X",
        "    LSR A",
        "    BCS " + pfx + "sw_slot_ok",
        "    INY",
        "    INY",
        "    INY",
        "    INY",
        pfx + "sw_slot_ok:",
        "    LDA $E5,X",
        "    BNE " + pfx + "sw_tall",
        "    LDA $0219,Y",
        "    CMP #$48",
        "    BEQ " + pfx + "done",
        "    LDA #$46",
        "    BNE " + pfx + "sw_store",
        pfx + "sw_tall:",
        "    LDA #$31",
        pfx + "sw_store:",
        "    STA $0219,Y",
        pfx + "done:",
        *(
            [
                "    LDA $03D0,X",
                "    AND #$F0",
                "    BEQ " + pfx + "ret",
                "    JMP $F19F",
                pfx + "ret:",
            ]
            if (physical_b and has_cold_clip)
            else []
        ),
        "    RTS",
    ] + ([
        # Exact native $F104 -> $F30F shrinking animation ($E5,X == 0, non-water): zero SwapPairs!
        pfx + "chg_sz:",
        "    LDA $E5,X",
        "    ORA $014F,X",
        "    BEQ " + pfx + "sz_ok",
        "    JMP " + pfx + "fallback",
        pfx + "sz_ok:",
        "    LDY $06C9,X",
        "    LDA $09",
        "    AND #$03",
        "    BNE " + pfx + "sz_pick",
        "    INY",
        "    CPY #$0A",
        "    BCC " + pfx + "sz_store",
        "    STA $070B,X",
        "    TAY",
        pfx + "sz_store:",
        "    TYA",
        "    STA $06C9,X",
        pfx + "sz_pick:",
        "    LDA #$88",
        "    LDX $F305,Y",
        "    BNE " + pfx + "sz_done",
        "    LDA #$28",
        pfx + "sz_done:",
        "    LDX $EE",
        "    JMP " + pfx + "pose_computed",
    ] if physical_b else []))
    if physical_b:
        # Remap all Pair-A player references to Pair-B physical addresses,
        # except inside fallback_post where SwapPairsEntry maps Pair B into Pair A slots.
        out = []
        in_swapped_post = False
        for ln in lines:
            if ln == pfx + "fallback_post:":
                out.append(ln)
                out.append("    JSR SwapPairsEntry")
                out.append("    LDX $EE")
                in_swapped_post = True
                continue
            if in_swapped_post and ln.startswith("    JMP " + pfx + "swim_foot"):
                out.append("    JSR SwapPairsEntry")
                out.append(ln)
                in_swapped_post = False
                continue
            if in_swapped_post:
                out.append(ln)
            else:
                for old, new in PAIRB_MAP.items():
                    if old in ln:
                        ln = ln.replace(old, new)
                out.append(ln)
        return out
    return lines


def wram_assembly(bank2_pages=0, bank2_src=0xC000, bank2_dst=0x6D00,
                  resident_pairb=False, swap_pairs_addr=0xF5E0, extra_segments=(),
                  include_floor_table=False, cold_clip_addr=None, overlap_copy_tails=False):
    has_extra_load = bank2_pages > 0 or bool(extra_segments)
    lines = [
        f".org ${WRAM_BASE:04X}",
        f"SwapPairsEntry = ${swap_pairs_addr:04X}",
    ] + ([f"ColdPairBClipDraw = ${cold_clip_addr:04X}"] if cold_clip_addr is not None else []) + [
        "    JMP FastDrawPairA",
        "    JMP FastFinishPairB",
    ]
    if has_extra_load:
        lines.append("    JMP LoadWRAMBank2")
    lines.extend([
        "",
        "FastDrawPairA:",
        "    LDA $E2",
        "    CMP #$01",
        "    BNE FallbackPairA",
        "    LDA $E5",
        "    CMP $6230",
        "    BNE FallbackPairA",
        "    LDA $E6",
        "    CMP $6231",
        "    BNE FallbackPairA",
        "    LDA $0C",
        "    ORA $0D",
        "    ORA $0170",
        "    ORA $0171",
        "    AND #$04",
        "    BEQ DrawPairA_NoVictory",
        "    LDA #$05",
        "    CMP $0C",
        "    BEQ FallbackPairA",
        "    CMP $0D",
        "    BEQ FallbackPairA",
        "    CMP $0170",
        "    BEQ FallbackPairA",
        "    CMP $0171",
        "    BEQ FallbackPairA",
        "DrawPairA_NoVictory:",
        "    LDX #$01",
        "    JSR DrawPlayerA",
        "    LDX #$00",
        "    JMP DrawPlayerA",
        "FallbackPairA:",
        "    LDA #$01",
        "    STA $C000",
        "    JSR $DA80",
        "    LDA #$06",
        "    STA $C000",
        "    RTS",
        "",
        "FastFinishPairB:",
    ])
    if resident_pairb:
        # Pair B stays in its physical addresses ($0170..$01CD, $6204..$623B) — ZERO SwapPairs!
        lines.extend([
            "    LDA $E2",
            "    CMP #$01",
            "    BNE FallbackPairB",
            "    LDA #$05",
            "    CMP $0C",
            "    BEQ FallbackPairB",
            "    CMP $0D",
            "    BEQ FallbackPairB",
            "    CMP $0170",
            "    BEQ FallbackPairB",
            "    CMP $0171",
            "    BEQ FallbackPairB",
            "DrawPairB_NoVictory:",
            "    LDX #$01",
            "    JSR DrawPlayerB",
            "    LDX #$00",
            "    JSR DrawPlayerB",
            # Physical PostDrawExtraPair (handles Y_page < 2 AND Y_page >= 2 natively, zero SwapPairs!)
            "    LDA $01B8",
            "    ORA $01B9",
            "    BNE NativeExtraSvc",
            "    LDX #$01",
            "@pdep:",
            "    LDA $0180,X",
            "    CMP #$02",
            "    BCS @pdep_pit",
            "    TXA",
            "    BCC @pdep_attr",
            "@pdep_pit:",
            "    LDA $09",
            "    LSR A",
            "    LSR A",
            "    LSR A",
            "    AND #$03",
            "@pdep_attr:",
            "    STA $00",
            "    LDA $018C,X",
            "    AND #$FC",
            "    ORA $00",
            "    STA $018C,X",
            "    LDA $01CC,X",
            "    AND #$C0",
            "    STA $018A,X",
            "    LDA #$00",
            "    STA $01CC,X",
            "    DEX",
            "    BPL @pdep",
            "    RTS",
            "NativeExtraSvc:",
            "    JSR SwapPairsEntry",
            "    JSR $AD70",
            "    JMP SwapPairsEntry",
            "FallbackPairB:",
            "    JSR SwapPairsEntry",
            "    LDA #$01",
            "    STA $C000",
            "    JMP $CF90",
            "",
        ])
    else:
        lines.extend([
            "    LDA $01C8",
            "    CMP #$44",
            "    BCC FallbackPairB",
            "    LDA $E2",
            "    CMP #$01",
            "    BNE FallbackPairB",
            "    LDA $0C",
            "    ORA $0D",
            "    ORA $0170",
            "    ORA $0171",
            "    AND #$04",
            "    BNE FallbackPairB",
            "    LDX #$01",
            "    JSR DrawPlayerB",
            "    LDX #$00",
            "    JSR DrawPlayerB",
            # Inline PostDrawExtraPair (identical to extra_pair_finish.asm)
            "    LDA $079A",
            "    ORA $079B",
            "    BNE NativeExtraSvc",
            "    LDA $A7",
            "    ORA $A8",
            "    CMP #$02",
            "    BCS NativeExtraSvc",
            "    LDA $03C4",
            "    AND #$FC",
            "    ORA #$01",
            "    STA $03C4",
            "    LDA $E1",
            "    AND #$C0",
            "    STA $0152",
            "    LDA $03C3",
            "    AND #$FC",
            "    STA $03C3",
            "    LDA $E0",
            "    AND #$C0",
            "    STA $0151",
            "    LDA #$00",
            "    STA $E1",
            "    STA $E0",
            "    LDX #$FF",
            "    JMP SwapBackFromB",
            "NativeExtraSvc:",
            "    JSR $AD70",
            "SwapBackFromB:",
            "    LDA #$01",
            "    STA $C000",
            "    JSR $C000",
            "    LDA #$06",
            "    STA $C000",
            "    RTS",
            "FallbackPairB:",
            "    LDA #$01",
            "    STA $C000",
            "    JMP $CF90",
            "",
        ])
    lines.extend(_emit_player_drawer("DrawPlayerA", custom=False))
    lines.append("")
    lines.extend(_emit_player_drawer("DrawPlayerB", custom=True, physical_b=resident_pairb,
                                     has_cold_clip=(cold_clip_addr is not None)))
    attr_bank_lines = [
        "    LDA $E5,X",
        "    CMP #$02",
        "    BNE @cb_norm",
        "    LDA $0711,X",
        "    BEQ @cb_fire",
        "    LDA #52",
        "    BNE @cb_base",
        "@cb_fire:",
        "    LDA $045D,X",
        "    LSR A",
        "    LSR A",
        "    LSR A",
        "    CLC",
        "    ADC #26",
        "    BNE @cb_base",
        "@cb_norm:",
        "    LDA $045D,X",
        "    LSR A",
        "    LSR A",
        "    LSR A",
        "@cb_base:",
        "    CLC",
        "    ADC CustomBaseBank,X",
        "    STA $01C6,X",
        "    LDA $03C3,X",
        "    AND #$FC",
        "    ORA #$02",
        "    STA $04",
        "    LDA $013A,X",
        "    AND #$02",
        "    BEQ @attr_r",
        "    LDA $04",
        "    ORA #$40",
        "    STA $04",
        "@attr_r:",
        "    LDA $04",
        "    LDY $EB",
        "    RTS",
    ]
    lines.extend([
        "",
        "DrawPlayerB_AttrBank:",
    ] + (_map_pairb(attr_bank_lines) if resident_pairb else attr_bank_lines) + [
        "",
        "WriteTallOAMXY:",
        "    LDA $03B8",
        "    STA $0200,Y",
        "    STA $0204,Y",
        "    CLC",
        "    ADC #$08",
        "    STA $0208,Y",
        "    STA $020C,Y",
        "    ADC #$08",
        "    STA $0210,Y",
        "    STA $0214,Y",
        "    ADC #$08",
        "    STA $0218,Y",
        "    STA $021C,Y",
        "    LDA $03AD",
        "    STA $0203,Y",
        "    STA $020B,Y",
        "    STA $0213,Y",
        "    STA $021B,Y",
        "    CLC",
        "    ADC #$08",
        "    STA $0207,Y",
        "    STA $020F,Y",
        "    STA $0217,Y",
        "    STA $021F,Y",
        "    RTS",
        "",
        "WriteSmallOAMXY:",
        "    LDA #$F8",
        "    STA $0200,Y",
        "    STA $0204,Y",
        "    STA $0208,Y",
        "    STA $020C,Y",
        "    LDA #$FC",
        "    STA $0201,Y",
        "    STA $0205,Y",
        "    STA $0209,Y",
        "    STA $020D,Y",
        "    LDA $03B8",
        "    CLC",
        "    ADC #$10",
        "    STA $0210,Y",
        "    STA $0214,Y",
        "    ADC #$08",
        "    STA $0218,Y",
        "    STA $021C,Y",
        "    LDA $03AD",
        "    STA $0213,Y",
        "    STA $021B,Y",
        "    CLC",
        "    ADC #$08",
        "    STA $0217,Y",
        "    STA $021F,Y",
        "    RTS",
        "",
        "CustomBaseBank:",
        "    .db $08, $48",
    ])
    if has_extra_load:
        lines.extend([
            "",
            "LoadWRAMBank2:",
        ])
        segs = list(extra_segments) if extra_segments else [(2, bank2_src, bank2_dst, bank2_pages * 256)]
        # Coalesce consecutive same-bank segments into shared 256B/64B unrolled loops (~9.15 cy/B).
        # All extra WRAM segments fit inside Interval 2 (VBlank #1 -> #2, 29,780 cy) with zero post-VBL2 cost!
        def emit_bank_batch(batch_idx, bank, items):
            lines.append(f"    LDA #${bank:02X}")
            lines.append("    STA $C000")
            # The balance build uses wider copies for the two bank-three tails.
            chunk_width = 96 if overlap_copy_tails and bank == 3 else 64
            chunks = []
            rem_items = []
            for src, dst, length in items:
                if length >= 256 and (length % 256) == 0:
                    pages = length // 256
                    lines.append("    LDX #$00")
                    lines.append(f"@b{batch_idx}_p:")
                    for p in range(pages):
                        lines.append(f"    LDA ${src + p * 256:04X},X")
                        lines.append(f"    STA ${dst + p * 256:04X},X")
                    lines.append("    INX")
                    lines.append(f"    BNE @b{batch_idx}_p")
                else:
                    off = 0
                    while off + chunk_width <= length:
                        chunks.append((src + off, dst + off))
                        off += chunk_width
                    if off < length:
                        if overlap_copy_tails and length >= chunk_width:
                            # Recopy the shared bytes instead of emitting a separate short loop.
                            chunks.append((src + length - chunk_width, dst + length - chunk_width))
                        else:
                            rem_items.append((src + off, dst + off, length - off))
            if chunks:
                lines.append(f"    LDX #${chunk_width - 1:02X}")
                lines.append(f"@b{batch_idx}_64:")
                for s, d in chunks:
                    lines.append(f"    LDA ${s:04X},X")
                    lines.append(f"    STA ${d:04X},X")
                lines.append("    DEX")
                lines.append(f"    BPL @b{batch_idx}_64")
            for r_idx, (s, d, rlen) in enumerate(rem_items):
                lines.append(f"    LDX #${rlen - 1:02X}")
                lines.append(f"@b{batch_idx}_r{r_idx}:")
                lines.append(f"    LDA ${s:04X},X")
                lines.append(f"    STA ${d:04X},X")
                lines.append("    DEX")
                lines.append(f"    BPL @b{batch_idx}_r{r_idx}")

        i = 0
        b_idx = 0
        while i < len(segs):
            bank = segs[i][0]
            items = []
            while i < len(segs) and segs[i][0] == bank:
                items.append((segs[i][1], segs[i][2], segs[i][3]))
                i += 1
            emit_bank_batch(f"s{b_idx}", bank, items)
            b_idx += 1
        lines.extend([
            "@wait_vbl2:",
            "    LDA $2002",
            "    BPL @wait_vbl2",
            "    RTS",
        ])
    if include_floor_table:
        from wram_terrain import build_floor_table
        floor_table = build_floor_table()
        lines.extend([
            "",
            ".pad $6D00, $FF",
            "FloorTileClass:",
        ])
        for row in range(0, 256, 16):
            lines.append("    .db " + ",".join(f"${v:02X}" for v in floor_table[row:row+16]))
    return "\n".join(lines) + "\n"
