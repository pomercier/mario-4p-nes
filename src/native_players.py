"""Unified native four-player physics generator (Mario, Luigi, Toad, Peach).

Single source of truth for per-player physical movement, jump/swim initiation,
max-speed/friction selection, gravity integration, scrolling/leashing, edge
clamping, animation/skidding, horizontal acceleration, and fractional motion.

Each physical player group compiles directly against its permanent physical RAM
addresses with zero Pair-A/Pair-B context swapping.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class PlayerPhysicsSpec:
    prefix: str
    lives: str
    state: str
    move_dir: str
    float_state: str
    vx: str
    vy: str
    x_hi: str
    x_lo: str
    y_hi: str
    y_lo: str
    form: str
    facing: str
    swimming: str
    prev_ab: str
    spr_attr: str
    offscreen: str
    y_frac: str
    vy_frac: str
    crouch: str
    coll_mask: str
    anim_timer: str
    abs_vx: str
    vert_force: str
    vert_force_dn: str
    change_sz: str
    spring: str
    joypad: str
    jump_swim_tmr: str
    x_frac: str
    jump_orig_yhi: str
    jump_orig_ylo: str
    vx_frac: str
    run_timer: str
    climb_timer: str
    is_p1p2: bool


P1P2_SPEC = PlayerPhysicsSpec(
    prefix="P12",
    lives="$075A,X",
    state="$0C,X",
    move_dir="$1C,X",
    float_state="$24,X",
    vx="$3D,X",
    vy="$56,X",
    x_hi="$6F,X",
    x_lo="$8B,X",
    y_hi="$A7,X",
    y_lo="$C3,X",
    form="$E5,X",
    facing="$013A,X",
    swimming="$014F,X",
    prev_ab="$0151,X",
    spr_attr="$03C3,X",
    offscreen="$03D0,X",
    y_frac="$0419,X",
    vy_frac="$0439,X",
    crouch="$045B,X",
    coll_mask="$047E,X",
    anim_timer="$06C7,X",
    abs_vx="$06F9,X",
    vert_force="$0707,X",
    vert_force_dn="$0709,X",
    change_sz="$070B,X",
    spring="$070D,X",
    joypad="$E0,X",
    jump_swim_tmr="$0774,X",
    x_frac="$0400,X",
    jump_orig_yhi="$0703,X",
    jump_orig_ylo="$0705,X",
    vx_frac="$0701,X",
    run_timer="$0776,X",
    climb_timer="$077F,X",
    is_p1p2=True,
)


def emit_player_physics(spec: PlayerPhysicsSpec, terrain_call_label: str):
    """Emit complete inlined native player physics for a 2-player physical group."""
    p = spec.prefix
    lines = [
        f"{p}_StepPlayer:",
        f"    LDA {spec.lives}",
        f"    BPL {p}_Alive",
        "    RTS",
        f"{p}_Alive:",
        f"    LDA {spec.state}",
        "    CMP #$08",
        f"    BNE {p}_NativeFallback",
        f"    LDA {spec.spring}",
        f"    BNE {p}_NativeFallback",
        f"    LDA {spec.float_state}",
        "    CMP #$03",
        f"    BEQ {p}_NativeFallback",
        f"    LDA {spec.y_hi}",
        "    CMP #$02",
        f"    BCS {p}_NativeFallback",
        f"    LDA {spec.change_sz}",
        f"    BNE {p}_NativeFallback",
        "    DEC $0462",
        "    STX $EE",
        # Exact $AF51..$AF92 (State 8 input filter + coop freeze check)
        "    LDA $0A",
        f"    BNE {p}_ChkCrouchIn",
        f"    LDY {spec.y_hi}",
        "    DEY",
        f"    BNE {p}_ClrIn",
        f"    LDA {spec.y_lo}",
        "    CMP #$D0",
        f"    BCC {p}_ChkCrouchIn",
        f"{p}_ClrIn:",
        "    LDA #$00",
        f"    STA {spec.joypad}",
        f"{p}_ChkCrouchIn:",
        f"    LDA {spec.joypad}",
        "    AND #$04",
        f"    BEQ {p}_ChkFreeze",
        f"    LDA {spec.float_state}",
        f"    BNE {p}_ChkFreeze",
        f"    LDA {spec.joypad}",
        "    AND #$03",
        f"    BEQ {p}_ChkFreeze",
        "    LDA #$00",
        f"    STA {spec.joypad}",
        f"{p}_ChkFreeze:",
        "    LDA $0461",
        f"    BEQ {p}_Move",
        "    LDA $DF",
        f"    BEQ {p}_Move",
        "    LDA #$00",
        "    STA $076A",
        "    RTS",
        f"{p}_NativeFallback:",
        "    JMP RunP1P2Fallback",
        "",
        # Exact $B1FF (PlayerMovementSubs)
        f"{p}_Move:",
        "    LDA #$00",
        f"    LDY {spec.form}",
        f"    BEQ {p}_StCrouch",
        f"    LDA {spec.float_state}",
        f"    BNE {p}_KpCrouch",
        f"    LDA {spec.joypad}",
        "    AND #$04",
        f"{p}_StCrouch:",
        f"    STA {spec.crouch}",
        f"{p}_KpCrouch:",
        # Jump / swim initiation ($B367..$B406)
        f"    LDA {spec.joypad}",
        "    AND #$80",
        f"    BEQ {p}_NoJump",
        f"    AND {spec.prev_ab}",
        f"    BNE {p}_NoJump",
        f"    LDA {spec.float_state}",
        f"    BEQ {p}_StartJS",
        f"    LDA {spec.swimming}",
        f"    BEQ {p}_NoJump",
        f"    LDA {spec.jump_swim_tmr}",
        f"    BNE {p}_StartJS",
        f"    LDA {spec.vy}",
        f"    BPL {p}_StartJS",
        f"{p}_NoJump:",
        f"    JMP {p}_Speeds",
        f"{p}_StartJS:",
        "    LDA #$20",
        f"    STA {spec.jump_swim_tmr}",
        "    LDY #$00",
        "    TYA",
        f"    STA {spec.y_frac}",
        f"    STA {spec.vy_frac}",
        f"    LDA {spec.y_hi}",
        f"    STA {spec.jump_orig_yhi}",
        f"    LDA {spec.y_lo}",
        f"    STA {spec.jump_orig_ylo}",
        "    LDA #$01",
        f"    STA {spec.float_state}",
        f"    LDA {spec.abs_vx}",
        "    CMP #$09",
        f"    BCC {p}_TierOk",
        "    INY",
        "    CMP #$10",
        f"    BCC {p}_TierOk",
        "    INY",
        "    CMP #$19",
        f"    BCC {p}_TierOk",
        "    INY",
        "    CMP #$1C",
        f"    BCC {p}_TierOk",
        "    INY",
        f"{p}_TierOk:",
        "    LDA #$01",
        "    STA $0724",
        f"    LDA {spec.swimming}",
        f"    BEQ {p}_LdJTbl",
        "    LDY #$05",
        "    LDA $0476",
        f"    BEQ {p}_LdJTbl",
        "    INY",
        f"{p}_LdJTbl:",
        "    LDA $B30E,Y",
        f"    STA {spec.vert_force}",
        "    LDA $B315,Y",
        f"    STA {spec.vert_force_dn}",
        "    LDA $B323,Y",
        f"    STA {spec.vy_frac}",
        "    LDA $B31C,Y",
        f"    STA {spec.vy}",
        f"    LDA {spec.swimming}",
        f"    BEQ {p}_JSfx",
        "    LDA #$04",
        "    STA $FF",
        f"    LDA {spec.y_lo}",
        "    CMP #$14",
        f"    BCS {p}_Speeds",
        "    LDA #$00",
        f"    STA {spec.vy}",
        f"    BEQ {p}_Speeds",
        f"{p}_JSfx:",
        "    LDA #$01",
        f"    LDY {spec.form}",
        f"    BNE {p}_StSfx",
        "    LDA #$80",
        f"{p}_StSfx:",
        "    STA $FF",
        "",
        # Max speeds & friction ($B407..$B478)
        f"{p}_Speeds:",
        "    LDY #$00",
        "    STY $00",
        f"    LDA {spec.float_state}",
        f"    BEQ {p}_GndSpd",
        f"    LDA {spec.abs_vx}",
        "    CMP #$19",
        f"    BCS {p}_SetMax",
        f"    BCC {p}_WlkSpd",
        f"{p}_GndSpd:",
        "    INY",
        "    LDA $0A",
        f"    BEQ {p}_WlkSpd",
        "    DEY",
        f"    LDA {spec.joypad}",
        "    AND #$03",
        f"    CMP {spec.move_dir}",
        f"    BNE {p}_WlkSpd",
        f"    LDA {spec.joypad}",
        "    AND #$40",
        f"    BNE {p}_SetRun",
        f"    LDA {spec.run_timer}",
        f"    BNE {p}_SetMax",
        f"{p}_WlkSpd:",
        "    INY",
        "    INC $00",
        "    LDA $06F4,X",
        f"    BNE {p}_IncFr",
        f"    LDA {spec.abs_vx}",
        "    CMP #$21",
        f"    BCC {p}_SetMax",
        f"{p}_IncFr:",
        "    INC $00",
        f"    BNE {p}_SetMax",
        f"{p}_SetRun:",
        "    LDA #$0A",
        f"    STA {spec.run_timer}",
        f"{p}_SetMax:",
        "    LDA $B32A,Y",
        "    STA $0459,X",
        "    LDA $B32D,Y",
        "    STA $045F,X",
        "    LDY $00",
        "    LDA $B331,Y",
        "    STA $06FD,X",
        "    LDA #$00",
        "    STA $06FB,X",
        f"    LDA {spec.facing}",
        f"    CMP {spec.move_dir}",
        f"    BEQ {p}_Float",
        "    ASL $06FD,X",
        "    ROL $06FB,X",
        "",
        # FloatState 0/1/2 dispatch ($B213..$B2A9)
        f"{p}_Float:",
        "    LDA #$18",
        f"    STA {spec.climb_timer}",
        f"    LDA {spec.float_state}",
        f"    BEQ {p}_StGnd",
        "    CMP #$01",
        f"    BEQ {p}_StJS",
        f"    LDA {spec.vert_force_dn}",
        f"    STA {spec.vert_force}",
        f"    JMP {p}_AirHV",
        f"{p}_StGnd:",
        f"    JSR {p}_AnimSkid",
        f"    LDA {spec.joypad}",
        "    AND #$03",
        f"    BEQ {p}_GndAcc",
        f"    STA {spec.facing}",
        f"{p}_GndAcc:",
        f"    JSR {p}_HorizAccel",
        f"    JSR {p}_HorizMove",
        "    STA $06FF",
        f"    JMP {p}_PostMove",
        f"{p}_StJS:",
        f"    LDY {spec.vy}",
        f"    BPL {p}_UseDn",
        f"    LDA {spec.joypad}",
        "    AND #$80",
        f"    AND {spec.prev_ab}",
        f"    BNE {p}_ChkSwA",
        f"    LDA {spec.jump_orig_ylo}",
        "    SEC",
        f"    SBC {spec.y_lo}",
        "    CMP $0724",
        f"    BCC {p}_ChkSwA",
        f"{p}_UseDn:",
        f"    LDA {spec.vert_force_dn}",
        f"    STA {spec.vert_force}",
        f"{p}_ChkSwA:",
        f"    LDA {spec.swimming}",
        f"    BEQ {p}_AirHV",
        f"    JSR {p}_AnimSkid",
        f"    LDA {spec.y_lo}",
        "    CMP #$14",
        f"    BCS {p}_SwFace",
        "    LDA #$18",
        f"    STA {spec.vert_force}",
        f"{p}_SwFace:",
        f"    LDA {spec.joypad}",
        "    AND #$03",
        f"    BEQ {p}_AirHV",
        f"    STA {spec.facing}",
        f"{p}_AirHV:",
        f"    LDA {spec.joypad}",
        "    AND #$03",
        f"    BEQ {p}_AirNoA",
        f"    JSR {p}_HorizAccel",
        f"{p}_AirNoA:",
        f"    JSR {p}_HorizMove",
        "    STA $06FF",
        # Vertical gravity integration (max $04.80)
        f"    LDA {spec.y_frac}",
        "    CLC",
        f"    ADC {spec.vy_frac}",
        f"    STA {spec.y_frac}",
        "    LDY #$00",
        f"    LDA {spec.vy}",
        f"    BPL {p}_VPos",
        "    DEY",
        f"{p}_VPos:",
        "    STY $07",
        f"    ADC {spec.y_lo}",
        f"    STA {spec.y_lo}",
        "    TYA",
        f"    ADC {spec.y_hi}",
        f"    STA {spec.y_hi}",
        f"    LDA {spec.vy_frac}",
        "    CLC",
        f"    ADC {spec.vert_force}",
        f"    STA {spec.vy_frac}",
        f"    LDA {spec.vy}",
        "    ADC #$00",
        f"    STA {spec.vy}",
        "    CMP #$04",
        f"    BMI {p}_PostMove",
        f"    LDA {spec.vy_frac}",
        "    CMP #$80",
        f"    BCC {p}_PostMove",
        "    LDA #$04",
        f"    STA {spec.vy}",
        "    LDA #$00",
        f"    STA {spec.vy_frac}",
        "",
        # PostMove: BBox type ($048A,X), MoveDir, Scroll ($ADC4), Fast Edge Clamp
        f"{p}_PostMove:",
        "    LDA #$01",
        f"    LDY {spec.form}",
        f"    BEQ {p}_StBox",
        "    LDA #$00",
        f"    LDY {spec.crouch}",
        f"    BEQ {p}_StBox",
        "    LDA #$02",
        f"{p}_StBox:",
        "    STA $048A,X",
        "    LDA #$01",
        f"    LDY {spec.vx}",
        f"    BEQ {p}_Scroll",
        f"    BPL {p}_StMDir",
        "    ASL A",
        f"{p}_StMDir:",
        f"    STA {spec.move_dir}",
        f"{p}_Scroll:",
        "    LDA $0461",
        f"    BEQ {p}_ScrOr",
        "    LDA $039E",
        f"    BEQ {p}_ChkScr",
        "    LDA $039F",
        f"    BEQ {p}_ChkScr",
        f"    BNE {p}_AddCry",
        f"{p}_ScrOr:",
        "    LDA $039E",
        "    ORA $039F",
        f"    BEQ {p}_ChkScr",
        f"{p}_AddCry:",
        "    CLC",
        "    ADC $06FF",
        "    STA $06FF",
        f"{p}_ChkScr:",
        "    LDA $0723",
        f"    BNE {p}_ZScr",
        "    LDA $03AD",
        "    CMP #$50",
        f"    BCC {p}_SoloChk",
        "    LDA $076F",
        f"    BNE {p}_CoopScr",
        f"{p}_SoloChk:",
        "    LDA $076F",
        f"    BNE {p}_ZScr",
        "    JSR $B577",
        "    CMP #$50",
        f"    BCC {p}_ZScr",
        f"    BCS {p}_DoScr",
        f"{p}_CoopScr:",
        "    JSR $FC77",
        f"    BCC {p}_ZScr",
        f"{p}_DoScr:",
        "    LDA $077A,X",
        f"    BNE {p}_ZScr",
        "    LDY $06FF",
        "    DEY",
        f"    BMI {p}_ZScr",
        "    INY",
        "    CPY #$02",
        f"    BCC {p}_FScr",
        "    DEY",
        f"{p}_FScr:",
        "    LDA $03AD",
        "    CMP #$70",
        f"    BCC {p}_AppScr",
        "    LDY $06FF",
        f"{p}_AppScr:",
        "    TYA",
        "    STA $076A",
        "    CLC",
        "    ADC $073D",
        "    STA $073D",
        "    TYA",
        "    CLC",
        "    ADC $071C",
        "    STA $071C",
        f"    BCC {p}_UpRE",
        "    INC $071A",
        f"{p}_UpRE:",
        "    JSR $AE7D",
        f"    JMP {p}_Edge",
        f"{p}_ZScr:",
        "    LDA #$00",
        "    STA $076A",
        # Fast Edge Clamp ($01 <= rel_x <= $EF -> skip $AE47/$F456!)
        f"{p}_Edge:",
        "    LDX $EE",
        f"    LDA {spec.x_lo}",
        "    SEC",
        "    SBC $071C",
        "    TAY",
        f"    LDA {spec.x_hi}",
        "    SBC $071A",
        f"    BNE {p}_FullEdge",
        "    TYA",
        f"    BEQ {p}_FullEdge",
        "    CMP #$F0",
        f"    BCC {p}_EdgeOk",
        f"{p}_FullEdge:",
        "    JSR $AE47",
        f"    JMP {p}_DoTerr",
        f"{p}_EdgeOk:",
        "    LDA #$00",
        "    STA $039E,X",
        f"{p}_DoTerr:",
        f"    JSR {terrain_call_label}",
        # Terrain can start a vertical pipe descent in this update. Keep
        # the priority bit just set by the pipe handler through the draw.
        "    LDX $EE",
        f"    LDA {spec.y_lo}",
        "    CMP #$40",
        f"    BCC {p}_ChkPit",
        f"    LDA {spec.spr_attr}",
        f"    BEQ {p}_ChkPit",
        f"    JSR {p}_ClearSpritePriority",
        f"{p}_ChkPit:",
        f"    LDA {spec.y_hi}",
        "    CMP #$02",
        f"    BMI {p}_Done",
        "    JMP RunP1P2Pit",
        f"{p}_Done:",
        "    RTS",
    ]
    return lines


def emit_anim_skid(spec: PlayerPhysicsSpec):
    p = spec.prefix
    return [
        f"{p}_AnimSkid:",
        "    LDY #$00",
        f"    LDA {spec.abs_vx}",
        "    CMP #$1C",
        f"    BCS {p}_AS_Clr",
        "    INY",
        "    CMP #$0E",
        f"    BCS {p}_AS_Btn",
        "    INY",
        f"{p}_AS_Btn:",
        f"    LDA {spec.joypad}",
        "    AND #$7F",
        f"    BEQ {p}_AS_St",
        "    AND #$03",
        f"    CMP {spec.move_dir}",
        f"    BNE {p}_AS_Trn",
        "    LDA #$00",
        f"{p}_AS_Clr:",
        "    STA $06F4,X",
        f"    JMP {p}_AS_St",
        f"{p}_AS_Trn:",
        f"    LDA {spec.abs_vx}",
        "    CMP #$0B",
        f"    BCS {p}_AS_St",
        f"    LDA {spec.facing}",
        f"    STA {spec.move_dir}",
        "    LDA #$00",
        f"    STA {spec.vx}",
        f"    STA {spec.vx_frac}",
        f"{p}_AS_St:",
        "    LDA $B479,Y",
        f"    STA {spec.anim_timer}",
        "    RTS",
    ]


def emit_horiz_accel(spec: PlayerPhysicsSpec):
    p = spec.prefix
    return [
        f"{p}_HorizAccel:",
        f"    AND {spec.coll_mask}",
        f"    BNE {p}_HA_Dir",
        f"    LDA {spec.vx}",
        f"    BEQ {p}_HA_StAbs",
        f"    BPL {p}_HA_Sub",
        f"    BMI {p}_HA_Add",
        f"{p}_HA_Dir:",
        "    LSR A",
        f"    BCC {p}_HA_Sub",
        f"{p}_HA_Add:",
        f"    LDA {spec.vx_frac}",
        "    CLC",
        "    ADC $06FD,X",
        f"    STA {spec.vx_frac}",
        f"    LDA {spec.vx}",
        "    ADC $06FB,X",
        f"    STA {spec.vx}",
        "    CMP $045F,X",
        f"    BMI {p}_HA_Abs",
        "    LDA $045F,X",
        f"    STA {spec.vx}",
        f"    JMP {p}_HA_StAbs",
        f"{p}_HA_Sub:",
        f"    LDA {spec.vx_frac}",
        "    SEC",
        "    SBC $06FD,X",
        f"    STA {spec.vx_frac}",
        f"    LDA {spec.vx}",
        "    SBC $06FB,X",
        f"    STA {spec.vx}",
        "    CMP $0459,X",
        f"    BPL {p}_HA_Abs",
        "    LDA $0459,X",
        f"    STA {spec.vx}",
        f"{p}_HA_Abs:",
        "    CMP #$00",
        f"    BPL {p}_HA_StAbs",
        "    EOR #$FF",
        "    CLC",
        "    ADC #$01",
        f"{p}_HA_StAbs:",
        f"    STA {spec.abs_vx}",
        "    RTS",
    ]


def emit_horiz_move(spec: PlayerPhysicsSpec):
    p = spec.prefix
    return [
        f"{p}_HorizMove:",
        f"    LDA {spec.vx}",
        f"    BEQ {p}_HM_Z",
        "    ASL A",
        "    ASL A",
        "    ASL A",
        "    ASL A",
        "    STA $01",
        "    LDY #$00",
        f"    LDA {spec.vx}",
        "    LSR A",
        "    LSR A",
        "    LSR A",
        "    LSR A",
        "    CMP #$08",
        f"    BCC {p}_HM_P",
        "    ORA #$F0",
        "    DEY",
        f"{p}_HM_P:",
        "    STA $00",
        "    STY $02",
        f"    LDA {spec.x_frac}",
        "    CLC",
        "    ADC $01",
        f"    STA {spec.x_frac}",
        "    PHP",
        f"    LDA {spec.x_lo}",
        "    ADC $00",
        f"    STA {spec.x_lo}",
        "    TYA",
        f"    ADC {spec.x_hi}",
        f"    STA {spec.x_hi}",
        "    PLP",
        "    LDA $00",
        "    ADC #$00",
        "    RTS",
        f"{p}_HM_Z:",
        "    STA $00",
        "    STA $02",
        "    CLV",
        "    RTS",
    ]


def emit_player_helpers(spec: PlayerPhysicsSpec):
    """Emit AnimAndSkid, HorizAccel, and HorizMove helpers for a physical group."""
    return emit_anim_skid(spec) + [""] + emit_horiz_accel(spec) + [""] + emit_horiz_move(spec)


def compact_render_rows_assembly():
    """Compact 108-byte Bank-1 $C500 fallback renderer for title demo / death / intermission."""
    return """.org $C500
RenderRows:
    LDA $01C8
    CMP #$44
    BCS RowSlowCustom
RowSlowNative:
    LDA $EFFB,X
    STA $00
    LDA $EFFC,X
    JSR $F4AA
    JSR HideTransparentNativeSprites
    JMP RowSlowNext
RowSlowCustom:
    LDA $EFFB,X
    CMP #$FC
    BEQ RowSlowBlank
    TYA
    SEC
    SBC $EB
    LSR A
    LSR A
    STA $00
    CPX #$60
    BCC RowSlowTile
    CPX #$C0
    BCS RowSlowTile
    LDA $00
    SEC
    SBC #$04
    STA $00
RowSlowTile:
    LDA $00
    CLC
    ADC $06
    STA $00
    ADC #$01
    JSR $F4AA
    JMP RowSlowNext
RowSlowBlank:
    LDA #$FC
    STA $00
    JSR $F4AA
    LDA #$F8
    STA $01F8,Y
    STA $01FC,Y
RowSlowNext:
    DEC $07
    BEQ RowSlowExit
    JMP RenderRows
RowSlowExit:
    RTS
HideTransparentNativeSprites:
    TYA
    SEC
    SBC #$08
    TAY
    LDA $0201,Y
    CMP #$FC
    BNE NativeSlowRight
    LDA #$F8
    STA $0200,Y
NativeSlowRight:
    LDA $0205,Y
    CMP #$FC
    BNE NativeSlowDone
    LDA #$F8
    STA $0204,Y
NativeSlowDone:
    TYA
    CLC
    ADC #$08
    TAY
    RTS
"""


BANK1_P1P2_MAIN = 0xC584       # Follows 129-byte compact RenderRows ($C500..$C580) up to $C8FF
BANK1_P1P2_ACCEL = 0xC487      # 121 B reclaimed ($C487..$C4FF, right after extra-pair-finish)
BANK1_P1P2_ANIM = 0xCF3D       #  99 B reclaimed ($CF3D..$CF9F, former split-rows dispatch)
BANK1_P1P2_HMOVE = 0xDF80      # 128 B reclaimed ($DF80..$DFFF, former split-rows/full-pose)
BANK1_P1P2_PRIORITY = 0xD8F4  # Twelve bytes after the native player helper.


def bank1_p1p2_assembly(terrain_wram_entry, fallback_wram_entry, pit_wram_entry):
    """Assemble compact $C500 RenderRows + RunNativeP1P2 in reclaimed Bank-1 $C500..$C8FF."""
    lines = [
        f"RunP1P2Terrain = ${terrain_wram_entry:04X}",
        f"RunP1P2Fallback = ${fallback_wram_entry:04X}",
        f"RunP1P2Pit = ${pit_wram_entry:04X}",
        f"P12_HorizAccel = ${BANK1_P1P2_ACCEL:04X}",
        f"P12_AnimSkid = ${BANK1_P1P2_ANIM:04X}",
        f"P12_HorizMove = ${BANK1_P1P2_HMOVE:04X}",
        f"P12_ClearSpritePriority = ${BANK1_P1P2_PRIORITY:04X}",
        compact_render_rows_assembly().rstrip(),
        "",
        f".org ${BANK1_P1P2_MAIN:04X}",
        "RunNativeP1P2:",
        "    LDX #$01",
        "    JSR P12_StepPlayer",
        "    LDX #$00",
        "    JMP P12_StepPlayer",
        "",
    ]
    lines.extend(emit_player_physics(P1P2_SPEC, "RunP1P2Terrain"))
    return "\n".join(lines) + "\n"


def bank1_p1p2_helper_segments():
    """Return small P1/P2 physics helpers for reclaimed Bank-1 slots."""
    return {
        BANK1_P1P2_ACCEL: f".org ${BANK1_P1P2_ACCEL:04X}\n" + "\n".join(emit_horiz_accel(P1P2_SPEC)) + "\n",
        BANK1_P1P2_ANIM: f".org ${BANK1_P1P2_ANIM:04X}\n" + "\n".join(emit_anim_skid(P1P2_SPEC)) + "\n",
        BANK1_P1P2_HMOVE: f".org ${BANK1_P1P2_HMOVE:04X}\n" + "\n".join(emit_horiz_move(P1P2_SPEC)) + "\n",
        BANK1_P1P2_PRIORITY: f""".org ${BANK1_P1P2_PRIORITY:04X}
    LDY {P1P2_SPEC.state}
    CPY #$03
    BEQ @descending
    AND #$DF
    STA {P1P2_SPEC.spr_attr}
@descending:
    RTS
""",
    }
