"""Generate Bank-1 fast enemy sprite drawers for Koopa ($00/$01/$03, walking & shells),
Buzzy ($02, walking & shells), Parakoopa ($0E/$0F/$10), rising/falling Podoboo ($0C),
visible Piranha Plant ($0D), and Goomba ($06 -> $D900).

Contract with FastEnemyGraphicsGate (Bank 7):
  Entry: X = $0B (enemy slot 0..4), A = $16,X in {$00..$03,$06,$0C,$0D,$0E..$10},
         $016A == 0, Bank 1 mapped at $C000.
  Return:
    C=0           -> Fully drawn; $EB = OAM offset, X = $0B. Caller runs $ED64 iff $03D2 != 0.
    C=1, A != 0   -> Goomba deferred to native $EC35 (common path); X = tile offset.
    C=1, A == 0   -> Defer to full native $EA88; X = $0B.
"""

BANK1_FAST_ENEMY = 0xC897         # 105 B free ($C897..$C8FF)
BANK1_FAST_SHELL = 0xCA11         #  47 B zero-padding ($CA11..$CA3F, swap-constants gap)
BANK1_FAST_PODOBOO_FALL = 0xCD5D  #  35 B free ($CD5D..$CD7F)
BANK1_FAST_PODOBOO = 0xCDB3       #  77 B free ($CDB3..$CDFF)
BANK1_FAST_ASYM = 0xD4ED          #  19 B free ($D4ED..$D4FF)
BANK1_FAST_SYM_TRAMP = 0xD6F0     #  16 B free ($D6F0..$D6FF)


def assembly_main(shell_addr=BANK1_FAST_SHELL, sym_tramp_addr=BANK1_FAST_SYM_TRAMP,
                  asym_addr=BANK1_FAST_ASYM):
    lines = [
        f".org ${BANK1_FAST_ENEMY:04X}",
        f"FastShellB1 = ${shell_addr:04X}",
        f"FastPiranhaSym = ${sym_tramp_addr:04X}",
        f"FastAsymDrawB1 = ${asym_addr:04X}",
        "FastEnemyDrawB1:",
        "    CMP #$06",
        "    BNE @not_goomba",
        "    JMP $D900",
        "@not_goomba:",
        "    CMP #$0C",
        "    BNE @not_pod",
        f"    JMP ${BANK1_FAST_PODOBOO:04X}",
        "@not_pod:",
        "    CMP #$0D",
        "    BNE @setup",
        "    LDY $3F,X",
        "    BMI @setup",
        "    LDY $0781,X",
        "    BNE @native",
        "@setup:",
        "    LDA $C5,X",
        "    STA $02",
        "    LDA $03AE",
        "    STA $05",
        "    LDA #$00",
        "    STA $0109",
        "    LDA $1E,X",
        "    STA $03",
        "    LDY $16,X",
        "    LDA $EA66,Y",
        "    ORA $03C5,X",
        "    STA $04",
        "    LDA $26,X",
        "    CMP #$02",
        "    BCC @walk_or_pir",
        "    JMP FastShellB1",
        "@walk_or_pir:",
        "    LDA $EA4B,Y",
        "    TAY",
        "    LDA $0790,X",
        "    CMP #$05",
        "    BCS @tile_ok",
        "    LDA $DF",
        "    BNE @tile_ok",
        "    LDA $09",
        "    AND #$08",
        "    BNE @tile_ok",
        "    TYA",
        "    ADC #$06",
        "    TAY",
        "@tile_ok:",
        "    LDA $16,X",
        "    CMP #$0D",
        "    BNE @asym",
        "    JMP FastPiranhaSym",
        "@asym:",
        "    JMP FastAsymDrawB1",
        "@native:",
        "    LDA #$00",
        "    SEC",
        "    RTS",
    ]
    return "\n".join(lines) + "\n"


def assembly_asym():
    # Bank 1 $D4ED..$D4FF (19 B cap): asymmetric 6-sprite draw epilogue (16 B <= 19 B).
    lines = [
        f".org ${BANK1_FAST_ASYM:04X}",
        "FastAsymDrawB1:",
        "    TYA",
        "    TAX",
        "    LDA #$18",
        "    JSR $83A6",
        "    STY $EB",
        "    JSR $D700",
        "    LDX $0B",
        "    CLC",
        "    RTS",
    ]
    return "\n".join(lines) + "\n"


def assembly_podoboo():
    # Handles BOTH rising ($58,X < 0) and falling ($58,X >= 0) Podoboo ($0C, state==0, $016A==0),
    # and exports FastSymDrawBody for Piranha Plant ($0D) and Koopa/Buzzy shells ($00..$03).
    # Fits <= 77 B at Bank 1 $CDB3..$CDFF; falling tile swap jumps to $CD5D (31 B <= 35 B).
    lines = [
        f".org ${BANK1_FAST_PODOBOO:04X}",
        "FastPodobooDraw:",
        "    LDA $C5,X",
        "    STA $02",
        "    LDA $03AE",
        "    STA $05",
        "    LDY #$00",
        "    LDA $58,X",
        "    BMI @p_up",
        "    INY",
        "@p_up:",
        "    STY $0109",
        "    LDA $03C5,X",
        "    ORA #$02",
        "    CPY #$00",
        "    BEQ @p_attr",
        "    ORA #$80",
        "@p_attr:",
        "    AND #$A3",
        "    STA $04",
        "    LDX #$CC",
        "FastSymDrawBody:",
        "    LDA #$00",
        "    STA $03",
        "    LDA #$18",
        "    JSR $83A6",
        "    STY $EB",
        "    JSR $D700",
        "    LDX $0B",
        "    LDY $EB",
        "    LDA $0109",
        "    BEQ @p_mir",
        f"    JMP ${BANK1_FAST_PODOBOO_FALL:04X}",
        "@p_mir:",
        "    LDA $04",
        "    ORA #$40",
        "    STA $0206,Y",
        "    STA $020E,Y",
        "    STA $0216,Y",
        "    CLC",
        "    RTS",
    ]
    return "\n".join(lines) + "\n"


def assembly_podoboo_fall():
    # Falling Podoboo ($0109 == 1): exact $EC87..$ECA3 (swap Row 1 $D0 and Row 2 $D7) + mirror right attrs.
    lines = [
        f".org ${BANK1_FAST_PODOBOO_FALL:04X}",
        "FastPodobooFall:",
        "    LDA #$D7",
        "    STA $0209,Y",
        "    STA $020D,Y",
        "    LDA #$D0",
        "    STA $0211,Y",
        "    STA $0215,Y",
        "    LDA $04",
        "    ORA #$40",
        "    STA $0206,Y",
        "    STA $020E,Y",
        "    STA $0216,Y",
        "    CLC",
        "    RTS",
    ]
    return "\n".join(lines) + "\n"


def assembly_sym_tramp(sym_body_addr):
    # Bank 1 $D6F0..$D6FF (16 B cap): mask $04 &= $A3 and jump into FastSymDrawBody with X = Y (11 B),
    # followed at +11 ($D6FB) by shared native fallback return (4 B) -> 15 B <= 16 B.
    lines = [
        f".org ${BANK1_FAST_SYM_TRAMP:04X}",
        "FastPiranhaSym:",
        "    TYA",
        "    TAX",
        "    LDA $04",
        "    AND #$A3",
        "    STA $04",
        f"    JMP ${sym_body_addr:04X}",
        "FastEnemyNativeRet:",
        "    LDA #$00",
        "    SEC",
        "    RTS",
    ]
    return "\n".join(lines) + "\n"


def assembly_shell(sym_tramp_addr=BANK1_FAST_SYM_TRAMP):
    # Bank 1 $CA11..$CA3F (47 B zero-padding): Koopa/Buzzy shells ($00..$03, state & $1F in {2,3},
    # including fireball-flipped $22 and sliding shells $82/$83). Fits in 47 B <= 47 B.
    lines = [
        f".org ${BANK1_FAST_SHELL:04X}",
        f"FastPiranhaSym = ${sym_tramp_addr:04X}",
        f"FastEnemyNativeRet = ${sym_tramp_addr + 11:04X}",
        "FastShellB1:",
        "    AND #$1E",
        "    CMP #$02",
        "    BNE @sh_nat",
        "    CPY #$02",
        "    BNE @sh_koopa",
        "    INC $02",
        "    LDY #$7E",
        "    BNE @sh_go",
        "@sh_koopa:",
        "    LDY #$5A",
        "    LDA $26,X",
        "    AND #$A0",
        "    ORA $DF",
        "    BNE @sh_go",
        "    LDA $0790,X",
        "    CMP #$05",
        "    BCS @sh_go",
        "    LDA $09",
        "    AND #$08",
        "    BNE @sh_go",
        "    LDY #$60",
        "@sh_go:",
        "    JMP FastPiranhaSym",
        "@sh_nat:",
        "    JMP FastEnemyNativeRet",
    ]
    return "\n".join(lines) + "\n"
