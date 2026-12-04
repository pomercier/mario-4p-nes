"""Generate unified Bank-2 cold head-bonk & side-pushback terrain resolvers for all 4 physical players.

Zero WRAM bytes and zero boot-copy cycles. Invoked only when a non-zero tile
appears in a player's head or side row (~5% of frames), avoiding both SwapPairs
and slow native $DE23 on inert solid ceilings ($62, $C4, $61...) and inert solid
side walls ($51, $62, $C0, $C1, $C4, $23, pipes...).
"""

from dataclasses import dataclass

BANK2_P3P4_SIDE = 0xC864          # 156 B free ($C864..$C8FF)
BANK2_P3P4_EDGE = 0xCA4B          # 105 B used ($CA4B..$CAB3)
BANK2_P3P4_COLD_MISC = 0xCAB4     #  76 B free ($CAB4..$CAFF)
BANK2_P3P4_HEAD = 0xCB8F          # 113 B free ($CB8F..$CBFF)
BANK2_P1P2_HEAD = 0xCDA2          #  94 B free ($CDA2..$CDFF)
BANK2_P3P4_BUMP = 0xD6B2          #  78 B free ($D6B2..$D6FF)
BANK2_MINISWAP_BUMP = 0xD78C      # 116 B free ($D78C..$D7FF)
BANK2_P1P2_SIDE = 0xDA74          # 140 B free ($DA74..$DAFF)
BANK2_P1P2_BUMP = 0xDDC0          #  64 B free ($DDC0..$DDFF)
BANK1_P3P4_FLOATEY = 0xC4E9       #  23 B free in Bank 1 ($C4E9..$C4FF)
BANK1_P3P4_COMMIT = 0xCF7A        #  22 B free in Bank 1 ($CF7A..$CF8F)
BANK1_P3P4_ENEMY_A = 0xCF9C       # 100 B free in Bank 1 ($CF9C..$CFFF)
BANK1_P3P4_ENEMY_B = 0xD899       # 103 B free in Bank 1 ($D899..$D8FF)
BANK1_P3P4_STOMP = 0xD64B         #  69 B free in Bank 1 ($D64B..$D68F)
BANK1_P3P4_KICK_TURN = 0xDE0D     # 115 B zero-padding in Bank 1 ($DE0D..$DE7F, palettes.bin gap)
BANK1_P3P4_TURN = 0xDEE0          #  32 B free in Bank 1 ($DEE0..$DEFF)
BANK1_P3P4_INJURE = 0xDFBE        #  66 B free in Bank 1 ($DFBE..$DFFF)
BANK3_P3P4_PLAT_A = 0xC86D        # 147 B free in Bank 3 ($C86D..$C8FF)
BANK3_P3P4_PLAT_B = 0xCBB1        #  79 B free in Bank 3 ($CBB1..$CBFF)
BANK3_P3P4_JUMP = 0xC569          # 151 B zero-padding in Bank 3 ($C569..$C5FF)
BANK3_FALLING_PLATFORM = 0xC8E2
BANK3_FALLING_FIELDS = 0xCA07
BANK3_FALLING_DISPATCH = 0xC5EB


@dataclass(frozen=True)
class PlayerTerrainCtx:
    name: str
    x_lo: str
    x_hi: str
    y_lo: str
    vx: str
    vy: str
    coll_mask: str


P1P2_CTX = PlayerTerrainCtx(
    name="P1P2",
    x_lo="$8B,X",
    x_hi="$6F,X",
    y_lo="$C3,X",
    vx="$3D,X",
    vy="$56,X",
    coll_mask="$047E,X",
)

P3P4_CTX = PlayerTerrainCtx(
    name="P3P4",
    x_lo="$017E,X",
    x_hi="$017C,X",
    y_lo="$0182,X",
    vx="$0178,X",
    vy="$017A,X",
    coll_mask="$0198,X",
)


def emit_head_resolver(ctx: PlayerTerrainCtx, floor_table_addr=0x6D00, bump_addr=None):
    """Emit exact SMB1 head probe + inert solid ceiling bonk ($DE83..$DED0).

    Entry: X=$EE, Y=H_row, ($06/$07)=left col, ($00/$01)=right col.
    Exit:  C=0 handled (air, ignored, inert ceiling bonk, or $26/water/$0778 bonk applied),
           C=1, A==$00 -> native $DE23 fallback (P1/P2 coin or P3/P4 99th-coin bump),
           C=1, A==$C2 -> P3/P4 resident coin pickup ($06=col, $02=row),
           C=1, A!=0 (non-coin) -> bumpable brick/? block ($04=tile, $05=col, $02=row) -> JSR $BCBD!
    Preserves X=$EE, ($06/$07), ($00/$01), $03.
    """
    p = f"ColdHead_{ctx.name}"
    is_p3p4 = ctx.name == "P3P4"
    return [
        f"{p}:",
        f"    LDA {ctx.x_lo}",
        "    AND #$0F",
        "    CMP #$08",
        "    BCS @right",
        "    LDA ($06),Y",
        "    BEQ @clr",
        "    STA $04",
        "    LDA $06",
        "    BCC @got",
        "@right:",
        "    LDA ($00),Y",
        "    BEQ @clr",
        "    STA $04",
        "    LDA $00",
        "@got:",
        "    STA $05",
        "    LDA $04",
        "    AND #$FE",
        "    CMP #$C2",
        "    BEQ @coin" if is_p3p4 else "    BEQ @fb",
        f"    LDA {ctx.vy}",
        "    BPL @clr",
        f"    LDA {ctx.y_lo}",
        "    AND #$0F",
        "    CMP #$04",
        "    BCC @clr",
        "    STY $02",
        "    LDY $04",
        f"    LDA ${floor_table_addr:04X},Y",
        "    AND #$02",
        *(
            [
                "    BNE @inert",
                f"    JMP ${bump_addr:04X}",
                "@inert:",
            ]
            if bump_addr is not None
            else ["    BEQ @fb"]
        ),
        # Exact SMB1 $DEA1..$DED0 for inert unbreakable ceiling ($62, $C4, $61, ...):
        "    LDA $02",
        "    STA $015D,X",
        "    LDA $05",
        "    STA $015F,X",
        "    LDA #$05",
        "    STA $0161,X",
        "    STX $06CE",
        "    LDA #$02",
        "    STA $FF",
        "    LDA #$01",
        f"    STA {ctx.vy}",
        "@clr:",
        "    CLC",
        "    RTS",
        *(
            [
                "@coin:",
                "    LDA $05",
                "    STA $06",
                "    STY $02",
                "    LDA #$C2",
                "    SEC",
                "    RTS",
                "@fb:",
                "    LDA #$00",
                "    SEC",
                "    RTS",
            ]
            if is_p3p4
            else [
                "@fb:",
                "    LDA #$00",
                "    SEC",
                "    RTS",
            ]
        ),
    ]


def emit_side_resolver(ctx: PlayerTerrainCtx, floor_table_addr=0x6D00):
    """Emit exact SMB1 side probes + inert ImpedePlayerMove ($DF49..$DFC4, $E1B2).

    Entry: X=$EE, Y=Y_lo, $02=$10 (tall: also test Y_up=Y_lo-$10) or $00 (small/crouch),
           ($06/$07)=left col, ($00/$01)=right col, coll_mask already initialized to $FF.
    Exit:  C=0 handled, A=$03 (left hit) or A=$05 (right or no hit) for exact $EB probe index;
           C=1 rare special side tile -> native $DE23.
    """
    p = f"ColdSide_{ctx.name}"
    is_p3p4 = ctx.name == "P3P4"
    return [
        f"{p}:",
        "    STY $04",
        "    LDA $02",
        f"    BEQ {p}_left_lo",
        "    TYA",
        "    SEC",
        "    SBC #$10",
        "    STA $05",
        "    TAY",
        "    LDA ($06),Y",
        f"    BNE {p}_left_chk",
        "    LDY $04",
        f"{p}_left_lo:",
        "    LDA ($06),Y",
        f"    BEQ {p}_try_right",
        f"{p}_left_chk:",
        *(["    STY $02"] if is_p3p4 else []),
        "    TAY",
        f"    LDA ${floor_table_addr:04X},Y",
        "    AND #$04",
        f"    BEQ {p}_fb_l" if is_p3p4 else f"    BEQ {p}_fb",
        # Exact SMB1 $E1C6..$E1FC (Left side hit: push right +1 if VX <= 0, mask $FD)
        f"{p}_imp_l:",
        f"    LDY {ctx.vx}",
        "    CPY #$01",
        f"    BPL {p}_mask_l",
        "    LDA #$10",
        "    STA $077A,X",
        "    LDA #$00",
        f"    STA {ctx.vx}",
        f"    INC {ctx.x_lo}",
        f"    BNE {p}_mask_l",
        f"    INC {ctx.x_hi}",
        f"{p}_mask_l:",
        "    LDA #$FD",
        f"    STA {ctx.coll_mask}",
        "    LDA #$03",
        "    CLC",
        "    RTS",
        f"{p}_try_right:",
        "    LDA $02",
        f"    BEQ {p}_right_lo",
        "    LDY $05",
        "    LDA ($00),Y",
        f"    BNE {p}_right_chk",
        "    LDY $04",
        f"{p}_right_lo:",
        "    LDA ($00),Y",
        f"    BEQ {p}_none",
        f"{p}_right_chk:",
        *(["    STY $02"] if is_p3p4 else []),
        "    TAY",
        f"    LDA ${floor_table_addr:04X},Y",
        "    AND #$04",
        f"    BEQ {p}_fb_r" if is_p3p4 else f"    BEQ {p}_fb",
        # Exact SMB1 $E1BD..$E1FC (Right side hit: push left -1 if VX >= 0, mask $FE)
        f"{p}_imp_r:",
        f"    LDY {ctx.vx}",
        f"    BMI {p}_mask_r",
        "    LDA #$10",
        "    STA $077A,X",
        "    LDA #$00",
        f"    STA {ctx.vx}",
        f"    LDA {ctx.x_lo}",
        f"    BNE {p}_dec_r",
        f"    DEC {ctx.x_hi}",
        f"{p}_dec_r:",
        f"    DEC {ctx.x_lo}",
        f"{p}_mask_r:",
        "    LDA #$FE",
        f"    STA {ctx.coll_mask}",
        f"{p}_none:",
        "    LDA #$05",
        "    CLC",
        "    RTS",
        *(
            [
                f"{p}_fb_r:",
                "    LDA $00",
                "    STA $06",
                f"{p}_fb_l:",
                "    TYA",
                "    AND #$FE",
                "    CMP #$C2",
                f"    BEQ {p}_fb_coin",
                "    LDA #$00",
                f"{p}_fb_coin:",
                "    SEC",
                "    RTS",
            ]
            if is_p3p4
            else [
                f"{p}_fb:",
                "    SEC",
                "    RTS",
            ]
        ),
    ]


def assembly_p3p4_side(base_addr=BANK2_P3P4_SIDE, floor_table_addr=0x6D00):
    lines = [
        f".org ${base_addr:04X}",
        "    JMP ColdSide_P3P4",
        "ColdImpede_P3P4:",
        "    LDA $0174,X",
        "    CMP #$01",
        "    BEQ ColdSide_P3P4_imp_r",
        "    BNE ColdSide_P3P4_imp_l",
    ]
    lines.extend(emit_side_resolver(P3P4_CTX, floor_table_addr))
    return "\n".join(lines) + "\n"


def assembly_p3p4_head(base_addr=BANK2_P3P4_HEAD, floor_table_addr=0x6D00, bump_addr=BANK2_P3P4_BUMP):
    lines = [f".org ${base_addr:04X}"]
    lines.extend(emit_head_resolver(P3P4_CTX, floor_table_addr, bump_addr=bump_addr))
    return "\n".join(lines) + "\n"


def assembly_p1p2_side(base_addr=BANK2_P1P2_SIDE, floor_table_addr=0x6D00):
    lines = [f".org ${base_addr:04X}"]
    lines.extend(emit_side_resolver(P1P2_CTX, floor_table_addr))
    return "\n".join(lines) + "\n"


def assembly_p1p2_head(base_addr=BANK2_P1P2_HEAD, floor_table_addr=0x6D00, bump_addr=BANK2_P1P2_BUMP):
    lines = [f".org ${base_addr:04X}"]
    lines.extend(emit_head_resolver(P1P2_CTX, floor_table_addr, bump_addr=bump_addr))
    return "\n".join(lines) + "\n"


def assembly_p1p2_bump(base_addr=BANK2_P1P2_BUMP):
    """Bank-2 ($D6B2, 78 B cap): P1/P2 head block bump check ($DE9B..$DECF)."""
    return f""".org ${base_addr:04X}
ColdHeadBump_P1P2:
    LDA $04
    JSR $E201
    LDX $EE
    LDA $02
    STA $015D,X
    LDA $05
    STA $015F,X
    LDA #$05
    STA $0161,X
    STX $06CE
    BCS @solid
    LDY $0A
    BEQ @vy1
    LDY $0778,X
    BNE @vy1
    LDA $04
    SEC
    RTS
@solid:
    LDA $04
    CMP #$26
    BEQ @vy1
    LDA #$02
    STA $FF
@vy1:
    LDA #$01
    STA $56,X
    CLC
    RTS
"""


def assembly_p3p4_bump(base_addr=BANK2_P3P4_BUMP):
    """Bank-2 ($DDC0, 64 B cap): P3/P4 head block bump check ($DE9B..$DECF) + 99-coin guard."""
    return f""".org ${base_addr:04X}
ColdHeadBump_P3P4:
    LDA $04
    JSR $E201
    LDX $EE
    LDA $02
    STA $015D,X
    LDA $05
    STA $015F,X
    LDA #$05
    STA $0161,X
    STX $06CE
    BCS @solid
    LDY $0A
    BEQ @vy1
    LDY $0778,X
    BNE @vy1
    LDA $01B0,X
    CMP #$63
    BEQ @fb0
    LDA $04
    SEC
    RTS
@fb0:
    LDA #$00
    SEC
    RTS
@solid:
    LDA $04
    CMP #$26
    BEQ @vy1
    LDA #$02
    STA $FF
@vy1:
    LDA #$01
    STA $017A,X
    CLC
    RTS
"""


def assembly_miniswap_bump(base_addr=BANK2_MINISWAP_BUMP, *, striker_velocity_only=False):
    """Bridge the physical owner to the native block-strike handler."""
    velocity = """    LDA $56,X
    LDY $017A,X
    STA $017A,X
    STY $56,X
"""
    loop = "    DEX\n    BPL @pair\n    LDX $EE\n"
    # Native block placement can read either player's position and state.
    # Only the striking player uses the vertical reaction velocity.
    bump_velocity = loop + velocity if striker_velocity_only else velocity + loop
    return f""".org ${base_addr:04X}
MiniSwapBumpB2:
    LDX #$01
@pair:
    LDA $8B,X
    LDY $017E,X
    STA $017E,X
    STY $8B,X
    LDA $6F,X
    LDY $017C,X
    STA $017C,X
    STY $6F,X
    LDA $C3,X
    LDY $0182,X
    STA $0182,X
    STY $C3,X
    LDA $24,X
    LDY $0176,X
    STA $0176,X
    STY $24,X
{bump_velocity}    LDA $E5,X
    LDY $0184,X
    STA $0184,X
    STY $E5,X
    LDA $045B,X
    PHA
    LDA $0194,X
    STA $045B,X
    PLA
    STA $0194,X
    LDA $A7,X
    LDY $0180,X
    STA $0180,X
    STY $A7,X
    RTS
"""


def assembly_p3p4_cold_misc(base_addr=BANK2_P3P4_COLD_MISC):
    """Bank-2 ($CAB4, 76 B cap): offloaded ColdChk0480P3P4 (44 B) + ColdTopRowsP3P4 (31 B) = 75 B."""
    return f""".org ${base_addr:04X}
ColdChk0480P3P4:
    LSR $05
    BCC @chk_p
    LDA $01B6
    BNE @clr
    LDY $06
    LDX #$58
    JSR $E5A3
    LDX $0B
    BCC @clr
@chk_p:
    LDA $05
    BEQ @done
    LDA $01B7
    BNE @clr
    LDY $06
    LDX #$54
    JSR $E5A3
    LDX $0B
    BCS @done
@clr:
    DEC $0480,X
@done:
    RTS
ColdTopRowsP3P4:
    LDY #$00
    LDA ($06),Y
    ORA ($00),Y
    BNE @top_nat
    LDA $0182,X
    CMP #$10
    BCC @top_emp
    LDY #$10
    LDA ($06),Y
    ORA ($00),Y
    BEQ @top_emp
@top_nat:
    SEC
    RTS
@top_emp:
    LDA #$FF
    STA $02
    CLC
    RTS
"""


def assembly_p3p4_edge(base_addr=BANK2_P3P4_EDGE):
    """Exact Bank-2 cold screen-edge clamp ($F456 + $AE4C..$AE73) for P3/P4."""
    return f""".org ${base_addr:04X}
ColdEdgeP3P4:
    LDY #$01
@loop:
    LDA $071C,Y
    SEC
    SBC $017E,X
    STA $07
    LDA $071A,Y
    SBC $017C,X
    LDX $F453,Y
    CMP #$00
    BMI @lookup
    LDX $F454,Y
    CMP #$01
    BPL @lookup
    LDA $07
    CMP #$38
    BCS @lookup
    LSR A
    LSR A
    LSR A
    AND #$07
    CPY #$01
    BCS @tax
    ADC #$08
@tax:
    TAX
@lookup:
    LDA $F443,X
    LDX $EE
    CMP #$00
    BNE @mask_ready
    DEY
    BPL @loop
@mask_ready:
    LDY #$00
    ASL A
    BCS @do_clamp
    INY
    ASL A
    ASL A
    BCC @done
@do_clamp:
    LDA $071C,Y
    SEC
    SBC $AE79,Y
    STA $017E,X
    LDA $071A,Y
    SBC #$00
    STA $017C,X
    LDA $01CC,X
    AND #$03
    CMP $AE7B,Y
    BEQ @done
    LDA #$00
    STA $0178,X
@done:
    RTS
"""


def assembly_p3p4_enemy_a(base_addr=BANK1_P3P4_ENEMY_A, part_b_addr=BANK1_P3P4_ENEMY_B,
                          commit_addr=BANK1_P3P4_COMMIT):
    """Bank-1 Part A of P3/P4 zero-swap enemy overlap + combat dispatcher (<=100B)."""
    return f""".org ${base_addr:04X}
EnemyPartB = ${part_b_addr:04X}
EnemyCommitB = ${commit_addr:04X}
ColdEnemyOverlapP3P4:
    LDA $16,X
    CMP #$2E
    BEQ @swap
    LDA $0480,X
    AND #$01
    STA $00
    LDA #$FF
    STA $01
    LDY #$00
@ploop:
    LDA @elig,Y
    AND $05
    BEQ @pnext
    LDA @hit,Y
    AND $05
    BNE @phit
    LDA $00
    BEQ @pnext
    LDA $01B6,Y
    BNE @clr480
    LDA @ohit,Y
    AND $05
    BNE @pnext
    LDA @oelig,Y
    AND $05
    BEQ @swap
@clr480:
    LDA #$00
    STA $00
    BEQ @pnext
@phit:
    LDA $01B8,Y
    BNE @swap
    LDA $00
    BNE @noop_hit
    JSR EnemyPartB
    BCS @swap
    LDA #$01
    STA $00
@noop_hit:
    STY $01
@pnext:
    INY
    CPY #$02
    BCC @ploop
    JMP EnemyCommitB
@swap:
    SEC
    RTS
@elig:  .db $01, $02
@hit:   .db $04, $08
@ohit:  .db $08, $04
@oelig: .db $02, $01
"""


def assembly_p3p4_commit(base_addr=BANK1_P3P4_COMMIT):
    """Bank-1 commit $0157,X and $0480,X bit 0 (17 B <= 22 B)."""
    return f""".org ${base_addr:04X}
ColdEnemyCommitP3P4:
    LDA $01
    BMI @no_157
    STA $0157,X
@no_157:
    LDA $0480,X
    AND #$FE
    ORA $00
    STA $0480,X
    CLC
    RTS
"""


def assembly_p3p4_floatey(base_addr=BANK1_P3P4_FLOATEY):
    """Bank-1 inline exact $DB89 AddFloateyNumber (19 B <= 23 B)."""
    return f""".org ${base_addr:04X}
AddFloateyB1:
    STA $0110,X
    LDA #$30
    STA $012C,X
    LDA $C5,X
    STA $011E,X
    LDA $03AE
    STA $0117,X
    RTS
"""


def assembly_p3p4_turn(base_addr=BANK1_P3P4_TURN):
    """Bank-1 inline exact $DC95 EnemyTurnaroundCheck (31 B <= 32 B, preserves Y)."""
    return f""".org ${base_addr:04X}
TurnaroundCheckB1:
    LDA $16,X
    CMP #$05
    BEQ @ta_ret
    CMP #$12
    BEQ @ta_do
    CMP #$0E
    BEQ @ta_do
    CMP #$07
    BCS @ta_ret
@ta_do:
    LDA #$00
    SEC
    SBC $3F,X
    STA $3F,X
    LDA $1E,X
    EOR #$03
    STA $1E,X
@ta_ret:
    RTS
"""


def assembly_p3p4_injure(base_addr=BANK1_P3P4_INJURE):
    """Bank-1 exact $DA83..$DAC2 physical Toad/Peach shrink (JSR $DD80) & kill (66 B <= 66 B)."""
    return f""".org ${base_addr:04X}
ColdInjureDir:
    LDA $0184,Y
    BEQ @ci_kill
    LDA #$00
    STA $0184,Y
    LDA #$08
    STA $01B6,Y
    ASL A
    STA $FF
    STY $04
    JSR $DD80
    LDY $04
    LDX $0B
    LDA #$0A
    BNE @ci_fin
@ci_kill:
    LDA #$01
    STA $FC
    LDA #$00
    STA $0178,Y
    LDA #$FC
    STA $017A,Y
    LDA #$0B
@ci_fin:
    STA $0170,Y
    LDA #$01
    STA $0176,Y
    LDA #$FF
    STA $DF
    LDA #$00
    STA $076A
    CLC
    RTS
"""


def assembly_p3p4_kick_turn(base_addr=BANK1_P3P4_KICK_TURN,
                            floatey_addr=BANK1_P3P4_FLOATEY,
                            turn_addr=BANK1_P3P4_TURN,
                            injure_addr=BANK1_P3P4_INJURE):
    """Bank-1 ($DE0D, 115 B cap): stationary shell kick + hurt-timer/turnaround gates."""
    return f""".org ${base_addr:04X}
AddFloateyB1 = ${floatey_addr:04X}
TurnaroundCheckB1 = ${turn_addr:04X}
ColdInjureDir = ${injure_addr:04X}
ColdShellKick:
    LDA #$08
    STA $FF
    LDA $26,X
    ORA #$80
    STA $26,X
    TYA
    STA $0392,X
    LDA $8D,X
    SEC
    SBC $017E,Y
    LDA $71,X
    SBC $017C,Y
    BMI @sk_left
    LDA #$01
    STA $1E,X
    LDA #$30
    BNE @sk_spd
@sk_left:
    LDA #$02
    STA $1E,X
    LDA #$D0
@sk_spd:
    STA $3F,X
    LDA #$03
    CLC
    ADC $047C,Y
    STY $04
    LDY $0790,X
    CPY #$03
    BCS @sk_fl
    LDA @sk_pts,Y
@sk_fl:
    JSR AddFloateyB1
    LDY $04
    CLC
    RTS
@sk_pts:
    .db $0A, $06, $04
ColdInjureTurnGate:
    LDA $01B6,Y
    BNE ColdInjureOk
    LDA $017E,Y
    SEC
    SBC $071C
    CMP $03AE
    LDA $1E,X
    BCC @it_lt
    CMP #$01
    BEQ ColdInjureDirGate
    BNE @it_ta
@it_lt:
    CMP #$01
    BNE ColdInjureDirGate
@it_ta:
    JSR TurnaroundCheckB1
ColdInjureDirGate:
    LDA $01B6,Y
    BNE ColdInjureOk
    JMP ColdInjureDir
ColdInjureOk:
    CLC
    RTS
"""


def assembly_p3p4_stomp(base_addr=BANK1_P3P4_STOMP,
                        floatey_addr=BANK1_P3P4_FLOATEY,
                        injure_dir_gate_addr=0xDE60):
    """Bank-1 ($D64B, 69 B cap): resident P3/P4 stomp ($DAC7/$DB37) for Goomba/Koopa/Buzzy."""
    return f""".org ${base_addr:04X}
AddFloateyB1 = ${floatey_addr:04X}
ColdInjureDirGate = ${injure_dir_gate_addr:04X}
ColdStompDispatch:
    LDA $16,X
    CMP #$12
    BNE @not_spiny
    JMP ColdInjureDirGate
@not_spiny:
    CMP #$05
    BEQ @st_swap
    CMP #$07
    BCS @st_swap
    LDA #$04
    STA $FF
    STA $26,X
    STY $04
    LDX $04
    INC $047C,X
    LDA $047C,X
    CLC
    ADC $078A,X
    INC $078A,X
    LDX $0B
    JSR AddFloateyB1
    LDY $0764
    LDA @st_tmr,Y
    STA $0790,X
    LDY $04
    LDA #$FC
    STA $017A,Y
    CLC
    RTS
@st_swap:
    SEC
    RTS
@st_tmr:
    .db $10, $0B
"""


def assembly_p3p4_enemy_b(base_addr=BANK1_P3P4_ENEMY_B,
                          shell_kick_addr=BANK1_P3P4_KICK_TURN,
                          stomp_addr=BANK1_P3P4_STOMP,
                          injure_turn_gate_addr=0xDE40,
                          injure_dir_gate_addr=0xDE60):
    """Bank-1 Part B ($D899, <=103 B): dispatch $0480==0 hit to resident stomp/kick/injure."""
    return f""".org ${base_addr:04X}
ColdShellKick = ${shell_kick_addr:04X}
ColdStompDispatch = ${stomp_addr:04X}
ColdInjureTurnGate = ${injure_turn_gate_addr:04X}
ColdInjureDirGate = ${injure_dir_gate_addr:04X}
ColdEnemyZero480P3P4:
    LDA $01B9
    BNE @swap
    LDA $16,X
    CMP #$0C
    BEQ @inj_d
    CMP #$0D
    BEQ @inj_d
    CMP #$12
    BEQ @chk_stomp
    CMP #$33
    BEQ @chk_stomp
    CMP #$15
    BCS @inj_d
    LDA $0A
    BEQ @inj_d
    LDA $26,X
    BMI @chk_stomp
    AND #$07
    CMP #$02
    BCC @chk_stomp
    LDA $16,X
    CMP #$06
    BEQ @ok
    JMP ColdShellKick
@chk_stomp:
    LDA $017A,Y
    BMI @st_hi
    BNE @stomp
@st_hi:
    LDA $16,X
    CMP #$07
    BCC @st_8a
    LDA $0182,Y
    CLC
    ADC #$0C
    CMP $C5,X
    BCC @stomp
@st_8a:
    LDA $078A,Y
    BNE @stomp
    JMP ColdInjureTurnGate
@stomp:
    JMP ColdStompDispatch
@inj_d:
    JMP ColdInjureDirGate
@ok:
    CLC
    RTS
@swap:
    SEC
    RTS
"""


def assembly_p3p4_jump(base_addr=BANK3_P3P4_JUMP):
    """Bank-3 ($C569, 151 B zero-padding): cold PairB_StartJumpSwim (frees ~100 B WRAM!)."""
    return f""".org ${base_addr:04X}
ColdStartJumpP3P4:
    LDA #$20
    STA $6206,X
    LDY #$00
    TYA
    STA $0190,X
    STA $0192,X
    LDA $0180,X
    STA $6232,X
    LDA $0182,X
    STA $6234,X
    LDA #$01
    STA $0176,X
    LDA $019E,X
    CMP #$09
    BCC @tier_done
    INY
    CMP #$10
    BCC @tier_done
    INY
    CMP #$19
    BCC @tier_done
    INY
    CMP #$1C
    BCC @tier_done
    INY
@tier_done:
    LDA #$01
    STA $0724
    LDA $0188,X
    BEQ @load_tbl
    LDY #$05
    LDA $0476
    BEQ @load_tbl
    INY
@load_tbl:
    LDA $B30E,Y
    STA $01A0,X
    LDA $B315,Y
    STA $01A2,X
    LDA $B323,Y
    STA $0192,X
    LDA $B31C,Y
    STA $017A,X
    LDA $0188,X
    BEQ @jump_sfx
    LDA #$04
    STA $FF
    LDA $0182,X
    CMP #$14
    BCS @done
    LDA #$00
    STA $017A,X
    RTS
@jump_sfx:
    LDA #$01
    LDY $0184,X
    BNE @store_sfx
    LDA #$80
@store_sfx:
    STA $FF
@done:
    RTS
"""


def assembly_p3p4_plat_a(base_addr=BANK3_P3P4_PLAT_A, helper_addr=BANK3_P3P4_PLAT_B):
    """Bank-3 cold Pair-B platform pre-filter ($24..$2C), zero WRAM bytes."""
    return f""".org ${base_addr:04X}
ColdTestPlatOverlap = ${helper_addr:04X}
ColdPlatFilterP3P4:
    CMP #$2B
    BCS @small
    LDY $FDE2,X
    STY $06
    JSR ColdTestPlatOverlap
    BCS @ret
    LDX $0B
    LDA $16,X
    CMP #$24
    BNE @no
    LDA $26,X
    BMI @no
    TAX
    LDY $FDE2,X
    STY $06
    JMP ColdTestPlatOverlap
@small:
    LDA $8D,X
    SEC
    SBC $071C
    TAY
    LDA $71,X
    SBC $071A
    BEQ @onscreen
    CMP #$FF
    BNE @no
    SEC
    RTS
@onscreen:
    CPY #$E8
    BCS @ret
    LDY #$00
    LDA $076F
    CMP #$03
    BCC @sploop
    INY
@sploop:
    LDA $01AE,Y
    BMI @spnext
    LDA $017E,Y
    CLC
    ADC #$10
    STA $00
    LDA $017C,Y
    ADC #$00
    STA $01
    LDA $00
    SEC
    SBC $8D,X
    STA $00
    LDA $01
    SBC $71,X
    BNE @spnext
    LDA $00
    CMP #$40
    BCC @yes
@spnext:
    DEY
    BPL @sploop
    BMI @no
@yes:
    SEC
    RTS
@no:
    CLC
@ret:
    RTS
"""


def assembly_p3p4_plat_b(base_addr=BANK3_P3P4_PLAT_B):
    """Bank-3 cold Pair-B platform bbox overlap test helper (<=79B)."""
    return f""".org ${base_addr:04X}
ColdTestPlatOverlap:
    LDX #$00
    LDA $076F
    CMP #$03
    BCC @loop
    INX
@loop:
    LDA $01AE,X
    BMI @next
    LDA $018E,X
    CMP #$F0
    BCS @next
    LDA $0180,X
    SBC #$00
    BNE @ychk
    LDA $0182,X
    CMP #$D0
@ychk:
    BCS @next
    STX $05
    LDY $06
    LDA #$54
    CPX #$00
    BEQ @box
    LDA #$58
@box:
    TAX
    JSR $E5A3
    BCS @ret
    LDX $05
@next:
    DEX
    BPL @loop
    CLC
@ret:
    RTS
"""


def assembly_falling_platform():
    """Call the existing $29 platform worker with its spatial and motion fields."""
    wrapper = f""".org ${BANK3_FALLING_PLATFORM:04X}
    JSR ${BANK3_FALLING_FIELDS:04X}
    JSR $D800
    JSR ${BANK3_FALLING_FIELDS:04X}
    LDX $0B
    RTS
TogglePlatformBoxSelectors:
    LDA $6278
    EOR #$54
    STA $6278
    STA $627A
    CLC
    ADC #$04
    STA $6279
    RTS
"""
    fields = [f'.org ${BANK3_FALLING_FIELDS:04X}', '    LDX #$01', '@actor:']
    for native, extra in ((0x0C, 0x0170), (0x24, 0x0176), (0x3D, 0x0178),
                          (0x56, 0x017A), (0x6F, 0x017C), (0x8B, 0x017E),
                          (0xA7, 0x0180), (0xC3, 0x0182)):
        fields.extend((f'    LDA ${native:02X},X', f'    LDY ${extra:04X},X',
                       f'    STA ${extra:04X},X', f'    STY ${native:02X},X'))
    for native, extra in ((0x03D0, 0x018E), (0x0439, 0x0192),
                          (0x047E, 0x0198), (0x075A, 0x01AE)):
        fields.extend((f'    LDA ${native:04X},X', f'    LDY ${extra:04X},X',
                       f'    STA ${extra:04X},X', '    TYA', f'    STA ${native:04X},X'))
    fields.extend(('    DEX', '    BMI @selectors', '    JMP @actor', '@selectors:',
                   f'    JMP ${BANK3_FALLING_PLATFORM+12:04X}'))
    dispatch = f""".org ${BANK3_FALLING_DISPATCH:04X}
    CMP #$29
    BNE @ordinary
    JSR ${BANK3_P3P4_PLAT_A:04X}
    BCC @done
    JSR ${BANK3_FALLING_PLATFORM:04X}
    CLC
@done:
    RTS
@ordinary:
    JMP ${BANK3_P3P4_PLAT_A:04X}
"""
    return wrapper, '\n'.join(fields)+'\n', dispatch
