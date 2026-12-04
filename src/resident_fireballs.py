"""Share the validated geometry and terrain code with the resident shot pass."""


FIELDS = {
    "$2C,X": "ShotState,X",
    "$5E,X": "ShotVY,X",
    "$77,X": "ShotXPage,X",
    "$93,X": "ShotX,X",
    "$AF,X": "ShotYPage,X",
    "$CB,X": "ShotY,X",
    "$0142,X": "ShotBounce,X",
    "$0492,X": "ShotBox,X",
}


def native_flight_assembly(worker):
    # Assemble the same gravity and integer step with the first pair's
    # zero-page addresses. The generic fractional tail already restores bank 6.
    start = worker.index("\nResidentFlight:")
    end = worker.index("\nResidentPositionReady:", start)
    motion = worker[start:end].replace(
        "    JSR ResidentFractionalX\n    JMP ResidentPositionReady",
        "    JMP NativeFractionalFlight",
    )
    fields = {resident.split(",")[0]: native.split(",")[0] for native, resident in FIELDS.items()}
    fields.update(ShotVX="$45", ShotYFraction="$0421", ShotVYFraction="$0441")
    return (
        ".org $DA00\n"
        + "".join(f"{label} = {address}\n" for label, address in fields.items())
        + motion
        + "\nResidentPositionReady:\n    RTS\n"
        + "\nNativeFractionalFlight:\n    TXA\n    CLC\n    ADC #$08\n    TAX\n    JMP $C900\n"
    )


def assembly(stage, worker, bubble_entry, column_table, hit_entry, geometry_entry, enemy_loop=None,
             resident_shot_cursors=False, defer_shot_boxes=False, split_collision_phase=False,
             cached_enemy_scan=False, unrolled_enemy_scan=False, masked_enemy_scan=False,
             resident_previous_actions=False, resident_pairb=False, bubble_check_page=None,
             fast_shot_draw=False, direct_draw_tail=False):
    def block(start, end):
        body = stage[stage.index(f"\n{start}:"):stage.index(end)].strip()
        for native, resident in FIELDS.items():
            body = body.replace(native, resident)
        return body.replace(start, start.replace("Fast", "Resident", 1), 1)

    if resident_pairb:
        # Read/write Toad & Peach directly at their physical addresses — zero SwapPairs!
        pairb_repls = [
            ("LDA $E0\n", "LDA $01CC\n"),
            ("LDA $E1\n", "LDA $01CD\n"),
            ("LDA $E0,X", "LDA $01CC,X"),
            ("LDA $075A,X", "LDA $01AE,X"),
            ("LDA $E5,X", "LDA $0184,X"),
            ("LDA $A7,X", "LDA $0180,X"),
            ("LDA $045B,X", "LDA $0194,X"),
            ("LDA $24,X", "LDA $0176,X"),
            ("LDA $06C7,X", "LDA $019A,X"),
            ("STA $0711,X", "STA $01AA,X"),
            ("STA $0772,X", "STA $01B2,X"),
            ("LDA $008B,Y", "LDA $017E,Y"),
            ("LDA $006F,Y", "LDA $017C,Y"),
            ("LDA $00C3,Y", "LDA $0182,Y"),
            ("LDY $013A,X", "LDY $0186,X"),
            ("JMP BubblePassEntry", "JMP BubblePassB"),
        ]
        for old, new in pairb_repls:
            if old not in worker:
                raise ValueError(f"Missing expected Pair-B projectile pattern: {old!r}")
            worker = worker.replace(old, new)

    if fast_shot_draw:
        # Bank 2 already hosts the $DE00/$DF00 horizontal/vertical clip mask tables.
        geometry = "\n".join([
            "ResidentFireballGeometry:",
            "    LDY ShotY,X",
            "    STY $03BA",
            "    LDA ShotBox,X",
            "    CMP #$07",
            "    BNE @native",
            "    LDA ShotYPage,X",
            "    CMP #$01",
            "    BNE @native",
            "    LDA $071A",
            "    CMP #$FF",
            "    BNE @camera_ok",
            "    LDA $071C",
            "    BMI @native",
            "@camera_ok:",
            "    LDA ShotX,X",
            "    SEC",
            "    SBC $071C",
            "    STA $03AF",
            "    LDA ShotXPage,X",
            "    SBC $071A",
            "    BNE @native",
            "    LDA $DF00,Y",
            "    LDY $03AF",
            "    ORA $DE00,Y",
            "    STA $00",
            "    STA $03D3",
            "    LDY $FDE8,X",
            "    LDA $03AF",
            "    STA $04A0,Y",
            "    CLC",
            "    ADC #$08",
            "    BCC @right_ok",
            "    LDA #$FF",
            "@right_ok:",
            "    STA $04A2,Y",
            "    LDA $03BA",
            "    STA $04A1,Y",
            "    CLC",
            "    ADC #$08",
            "    STA $04A3,Y",
            "    RTS",
            "@native:",
            "    JMP ResidentLegacyGeometry",
        ])
    else:
        geometry = block("FastFireballGeometry", "; Native fireballs move")
        fallback = "    LDX $0B\n    JSR $F3CC\n    JMP $E4A8"
        if geometry.count(fallback) != 1:
            raise ValueError("Unexpected native fireball geometry fallback")
        geometry = geometry.replace(fallback, "    JMP ResidentLegacyGeometry")
    odd_geometry = ""
    if cached_enemy_scan or masked_enemy_scan:
        worker = worker.replace("RunResidentOwners:\n", "RunResidentOwners:\n"
                                "    LDA #$FF\n    STA $628A\n")
    if cached_enemy_scan or unrolled_enemy_scan:
        worker = worker.replace("    JSR ResidentFireballEnemyLoop", "    JSR $C925")
    if defer_shot_boxes:
        box_setup = "    STA $03D3\n    LDY $FDE8,X"
        if geometry.count(box_setup) != 1:
            raise ValueError("Unexpected resident fireball collision rectangle entry")
        geometry = geometry.replace(box_setup, "    STA $03D3\n    LDA $09\n    LSR A\n"
                                    "    BCS @geometry_done\n    LDY $FDE8,X")
        geometry = geometry.replace("    STA $04A3,Y\n    RTS", "    STA $04A3,Y\n@geometry_done:\n    RTS")
    if split_collision_phase:
        even_entry = "ResidentPositionReady:\n    JSR ResidentFireballGeometry"
        parity_check = "    LDA $09\n    LSR A\n    BCS ResidentDrawFlight\n"
        if worker.count(even_entry) != 1 or worker.count(parity_check) != 1:
            raise ValueError("Unexpected resident projectile flight dispatch")
        draw_target = "FastDrawFireball" if fast_shot_draw else "$B607"
        worker = worker.replace(even_entry, "ResidentPositionReady:\n    LDA $09\n    LSR A\n"
                               "    BCS ResidentOddFlight\n    JSR ResidentFireballGeometry")
        worker = worker.replace(parity_check, "").replace(
            "ResidentFractionalX:\n", "ResidentOddFlight:\n    JSR ResidentOddGeometry\n"
            "    JSR ResidentFireballBackground\n    LDA $03D3\n    AND #$CC\n"
            f"    BNE ResidentClearFlight\n    JMP {draw_target}\n\nResidentFractionalX:\n")
        if fast_shot_draw:
            worker = worker.replace("ResidentDrawFlight:\n    JMP $B607",
                                    "ResidentDrawFlight:\n    JMP FastDrawFireball")
        box_start = geometry.index("    LDY $FDE8,X")
        odd_geometry = (geometry[:box_start].replace("ResidentFireballGeometry:", "ResidentOddGeometry:")
                        + "    RTS\n@native:\n    JMP ResidentLegacyGeometry\n")
    terrain = block("FastFireballBackground", "\nFastFireballEnemyCollision:")
    if fast_shot_draw:
        # ((Y + 8) & $F0) - $20 == (Y - $18) & $F0 for all Y >= $18 (saves 4 cy/shot).
        terrain = terrain.replace(
            "    CLC\n    ADC #$08\n    AND #$F0\n    SEC\n    SBC #$20",
            "    SEC\n    SBC #$18\n    AND #$F0",
        )
    # Only unusual camera or box states need this bridge. Those cases still
    # use the exact native calculation with the five fields it reads.
    fields = [(native, FIELDS[native]) for native in
              ("$77,X", "$93,X", "$AF,X", "$CB,X", "$0492,X")]
    bridge = ["ResidentLegacyGeometry:"]
    for native, resident in fields:
        bridge.extend((f"    LDA {native}", "    PHA", f"    LDA {resident}", f"    STA {native}"))
    bridge.append(f"    JSR ${geometry_entry:04X}")
    for native, _ in reversed(fields):
        bridge.extend(("    PLA", f"    STA {native}"))
    bridge.append("    RTS")
    cursor = 0x019C if resident_shot_cursors else 0x06F2
    prev_actions = 0x018A if (resident_previous_actions or resident_pairb) else 0x0151
    definitions = (f"ShotOwnerCursor = ${cursor:04X}\n"
                   f"PreviousShotActions = ${prev_actions:04X}\n"
                   f"RESIDENT_COLLISION_LOOP = {int(enemy_loop is not None)}\n"
                   f"BubblePassEntry = ${bubble_entry:04X}\n"
                   f"ColumnNibble = ${column_table:04X}\n"
                   f"ResidentEnemyHitEntry = ${hit_entry:04X}\n")
    if direct_draw_tail:
        worker = worker.replace("    JSR $C925", "    JMP $C925")
    parts = [worker.strip(), geometry, terrain]
    if not resident_pairb:
        parts.append("\n".join(bridge))
    if enemy_loop is not None:
        parts.append(enemy_loop.replace(".org $D7FA", "ResidentFireballEnemyLoop:")
                     .replace("$2C,X", "ShotState,X").replace("JSR $D85D", "JSR ResidentEnemyHitEntry"))
    if odd_geometry:
        parts.append(odd_geometry)
    if fast_shot_draw:
        parts.append("\n".join([
            "FastDrawFireball:",
            "    LDA #$04",
            "    STA $EB",
            "    LDY $074D",
            "    BIT $6240",
            "    BVC @desc",
            "    TYA",
            "    CLC",
            "    ADC #$04",
            "    BCS @wrap_asc",
            "    STA $074D",
            "@draw:",
            "    LDA $03BA",
            "    STA $0200,Y",
            "    LDA $03AF",
            "    STA $0203,Y",
            "    LDA $0153",
            "    STA $0201,Y",
            "    LDX $EE",
            "    LDA $0154",
            "    EOR $B62A,X",
            "    STA $0202,Y",
            "    LDX $0B",
            "    RTS",
            "@desc:",
            "    TYA",
            "    SEC",
            "    SBC #$04",
            "    CMP #$84",
            "    BCC @wrap_desc",
            "    TAY",
            "    STY $074D",
            "    BCS @draw",
            "@wrap_asc:",
            "    JSR $809C",
            "    JMP @draw",
            "@wrap_desc:",
            "    JSR $8017",
            "    JMP @draw",
        ]))
    if resident_pairb:
        if bubble_check_page is None:
            raise ValueError("bubble_check_page is required when resident_pairb=True")
        helper = (
            ".org $D250\n"
            + "\n".join(bridge) + "\n"
            + f"BubblePassB:\n"
            f"    LDX #$02\n"
            f"    LDA #$80\n"
            f"    STA $628D\n"
            f"    LDY $EE\n"
            f"    LDA $0180,Y\n"
            f"    JMP ${bubble_check_page:04X}\n"
            f"BubbleSpawnB:\n"
            f"    LDA $07A8,X\n"
            f"    AND #$01\n"
            f"    STA $07\n"
            f"    LDA $DC,X\n"
            f"    CMP #$F8\n"
            f"    BNE BubbleSpawnBMove\n"
            f"    LDA $078C\n"
            f"    BNE BubbleSpawnBDone\n"
            f"    LDY $EE\n"
            f"    LDA $0461\n"
            f"    BEQ BubbleSpawnBPos\n"
            f"    LDA $07A7\n"
            f"    AND #$01\n"
            f"    TAY\n"
            f"    LDA $0170,Y\n"
            f"    CMP #$02\n"
            f"    BEQ BubbleSpawnBDone\n"
            f"BubbleSpawnBPos:\n"
            f"    LDA $0186,Y\n"
            f"    LSR A\n"
            f"    LDA #$00\n"
            f"    BCC BubbleSpawnBAddX\n"
            f"    LDA #$07\n"
            f"BubbleSpawnBAddX:\n"
            f"    ADC $017E,Y\n"
            f"    STA $A4,X\n"
            f"    LDA $017C,Y\n"
            f"    ADC #$00\n"
            f"    STA $88,X\n"
            f"    LDA $0182,Y\n"
            f"    CLC\n"
            f"    ADC #$08\n"
            f"    STA $DC,X\n"
            f"    LDA #$01\n"
            f"    STA $C0,X\n"
            f"    LDY $07\n"
            f"    LDA $B69C,Y\n"
            f"    STA $078C\n"
            f"BubbleSpawnBMove:\n"
            f"    JMP $B681\n"
            f"BubbleSpawnBDone:\n"
            f"    RTS\n"
            f"    .pad $D300, $FF\n"
        )
        return definitions + helper + "\n\n".join(parts) + "\n"
    return definitions + "\n\n".join(parts) + "\n"
