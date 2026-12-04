; Fixed-bank runtime for the production cartridge.
VRAM_COLUMN_OFFSET = $6100

.org $F5E0

; Unrolled player context; scores are exchanged only when points are awarded.
; Bank 1 is unused in the received 64 KiB PRG. Keep the current 16 KiB
; gameplay bank at $8000 and temporarily map only the $C000 window. Both
; interrupt handlers remain in the fixed $E000 bank; nested NMIs skip game
; work while $074C is busy. Restore bank 6 before calling native collisions.
SwapPairs:
    LDA #$01
    STA $C000
    JSR $C000
RestoreNativeBank:
    LDA #$06
    STA $C000
    RTS

InitPairB:
    LDA #$02
    STA $C000
    JSR $CE00
    JMP RestoreNativeBank

InitPairBEntrance:
    LDA #$02
    STA $C000
    JSR $D000
    JMP RestoreNativeBank

RunPlayerGfx_And_PairB:
    JSR $6400
    LDA $E2
    CMP #$01
    BNE @rpb_exit
    LDA $E3
    CMP #$03
    BCC @rpb_exit
    LDA $076F
    CMP #$02
    BCS @rpb_cont
@rpb_exit:
    RTS
@rpb_cont:
    LDA $623C
    BEQ @entrance_ready
    JSR InitPairBEntrance
    ; A has only initialized on this update. Rendering B now avoids giving
    ; it one extra entrance-physics step before A's first movement step.
    JSR SwapPairs
    JMP @pb_endw
@entrance_ready:

    ; Unrolled @cp_jp (saves 19 cycles/frame):
    LDA $01BC
    STA $01CC
    LDA $01BD
    STA $01CD

    ; The two-player engine moved the operating-mode task to zero page $E3.
    ; Testing the old address suppresses pair B inputs during normal play.
    LDA $E3
    CMP #$04
    BCC @cp_jp_done
    SBC #$03
    CMP #$01
    BEQ @st_jp
    LDA #$00
@st_jp:
    STA $01CC
    STA $01CD
@cp_jp_done:
    JSR SwapPairs
    ; Native $0462 counts the two actors still to run in THIS pair. Reusing
    ; A's exhausted counter underflowed it, allowing both B actors to advance
    ; the level during the same update (1-1 went straight to 1-3).
    LDA #$02
    STA $0462
    .dsb 2,$EA
; This fixed-bank bridge fits in the old second-pair projectile dispatcher.
@resident_enemy_hit:
    LDA #$06
    STA $C000
    JSR $D85D
    LDA #$02
    STA $C000
    RTS
@no_fb:
    JSR CheckPairBEnemies
@pb_endw:
    JSR $6403
    LDA $0170
    CMP #$06
    BEQ @pb_dead
    LDA $076F
    CMP #$03
    BCC @rpb_done
    LDA $0171
    CMP #$06
    BNE @rpb_done
@pb_dead:
    JSR PlayerDeath_4P
@rpb_done:
    RTS

    ; Preserve downstream fixed-bank entries used by other native workers.
EnemyBoundsGate:
    ; The native AND uses $44 or $48. If neither can produce a bit,
    ; continue at the native flag and collision rectangle stores.
    LDA $03D2
    AND #$4C
    BNE @native
    JMP $E4E1
@native:
    JMP $E4BA
LoadWRAMAndWaitVBL2:
    LDA #$00
    STA $C000
    JSR $D512
    JMP RestoreNativeBank
    .dsb 3,$EA

    ; Keep following fixed-bank addresses shared with the reference build.

CheckPairBEnemies:
    ; Slot 5 is the shared power-up, not an ordinary enemy. Both extra
    ; players must be allowed to collect it in its emerged state ($02).
    LDX #$05
@chk_eloop:
    STX $0B
    LDA $0F,X
    BEQ @next_e
    LDA $16,X
    CMP #$24
    BCC @not_large_platform
    CMP #$2D
    BCS @not_large_platform
    JSR CheckPairBPlatform
    JMP @next_e
@not_large_platform:
    ; Match native dispatch: flag/vine/fireworks/background objects do not
    ; own an enemy hitbox. Their stale bytes must never injure an actor.
    CMP #$16
    BCC @ordinary_enemy
    CMP #$2D
    BEQ @ordinary_enemy
    JSR $D95D
    BCC @next_e
@ordinary_enemy:
    LDY #$00
    JSR $D97C
    LDX $0B
    LDA $0F,X
    BEQ @tag_flt
    ; Native D97C handles flattened enemies and kickable shells itself.
    ; P4 must still collide with a shell when P3 missed it.
    LDA $076F
    CMP #$03
    BCC @tag_flt
    LDY #$01
    JSR $D97C
@tag_flt:
    LDX $0B
    LDA $012C,X
    CMP #$30
    BNE @next_e
    LDA $0157,X
    ORA #$02
    STA $0157,X
@next_e:
    DEX
    BPL @chk_eloop
    RTS

CheckPairBPlatform:
    LDA #$03
    STA $C000
    JSR $D800
    JMP RestoreNativeBank

; Render custom tiles in the native row drawing pass. The native engine
; still chooses the pose, coordinates, facing, clipping and animation timing.
; Pair A and the intermission retain their original tile loading path.
DrawPlayerRow:
    LDA $C000
    CMP #$A5
    BEQ @mapped
    LDA #$01
    STA $C000
    JSR $C500
    JMP RestoreNativeBank
@mapped:
    JMP $C500

FastDrawPair:
    LDA #$01
    STA $C000
    JSR $DA80
    JMP RestoreNativeBank

FastEnemyRowsGate:
    LDA #$01
    STA $C000
    JSR $D700
    JMP RestoreNativeBank

FastEnemyGraphicsGate:
    LDA $16,X
    LDY $016A
    BNE @native
    CMP #$06
    BEQ @go_b1
    CMP #$04
    BCC @go_b1
    CMP #$0C
    BCC @native
    CMP #$0E
    BCC @chk_st0
    CMP #$11
    BCS @native
@chk_st2:
    LDY $26,X
    CPY #$02
    BCS @native
@go_b1:
    LDY #$01
    STY $C000
    JSR $C897
    LDY #$06
    STY $C000
    BCC @fast_done
    CMP #$00
    BEQ @native
    BNE @common
@chk_st0:
    LDY $26,X
    BEQ @go_b1
    BNE @native
@fast_done:
    LDA $03D2
    BEQ @skip_clip
    JSR $ED64
@skip_clip:
    JMP RecordEnemyGraphics
@common:
    JSR $EC35
    JMP RecordEnemyGraphics
@native:
    JSR $EA88
RecordEnemyGraphics:
    PHP
    PHA
    TXA
    PHA
    LDX $0B
    LDA $EB
    STA $6220,X
    PLA
    TAX
    PLA
    PLP
    RTS

PowerupGraphicsGate:
    JSR $E8DB
    JMP RecordEnemyGraphics

FastPlayerBackground:
    .dsb 2,$EA
    BCC @done
@native:
    JMP $DE23
@done:
    RTS

PlayerAttributeHook:
    LDA $01C8
    CMP #$44
    BCS @custom
    JMP $F346
@custom:
    LDX $EE
    RTS

; Preserve native palette handling for Mario/Luigi. Set the custom character's
; bank and tile base once per drawing pass, not once per tile after drawing.
FirePlayerAttributes:
    LDA $03C3,X
    ; F233 reloads Y before use. Palette0/1 are now updated independently,
    ; so the old fire-form tests no longer select any different attribute.
    STA $04
    LDA $01C8
    CMP #$44
    BCS @custom
    RTS
@custom:
    LDA $04
    AND #$FC
    ORA #$02
    STA $04

    LDA $6246,X
    STA $06
    LDA $045D,X
    LSR A
    LSR A
    LSR A
    CMP #26
    BCC @pose
    LDA #23
@pose:
    STA $00
    LDA $E5,X
    CMP #$02
    BNE @normal
    LDA $0711,X
    BEQ @fire
    LDA #26
    STA $00
@fire:
    LDA $00
    CLC
    ADC #26
    STA $00
@normal:
    LDA $00
    CLC
    ADC RemapBaseBank,X
    STA $01C6,X
    RTS

RemapBaseTile:
    .db $B0, $C0
RemapBaseBank:
    .db $08, $48

; Exact native 8x8 geometry and masks throughout the visible horizontal page.
; Keep native handling for other pages, unusual boxes and world-coordinate wrap.
FastFireballGeometry:
    LDA $CB,X
    STA $03BA
    LDA $0492,X
    CMP #$07
    BNE @native
    LDA $AF,X
    CMP #$01
    BNE @native
    LDA $071A
    CMP #$FF
    BNE @camera_ok
    LDA $071C
    BMI @native
@camera_ok:
    ; Keep the low-byte subtraction carry for the high byte. The guards
    ; above do not need the relative X, so no second compare is necessary.
    LDA $93,X
    SEC
    SBC $071C
    STA $03AF
    LDA $77,X
    SBC $071A
    BNE @native
    ; Exact native masks for every pixel in the visible horizontal page,
    ; including the partially clipped right/bottom bands.
    LDA #$00
    STA $00
    LDA $CB,X
    CMP #$E0
    BCC @horizontal
    LSR A
    LSR A
    LSR A
    AND #$03
    TAY
    LDA FireVerticalBits,Y
    STA $00
@horizontal:
    LDA $03AF
    BEQ @left_edge
    CMP #$E8
    BCC @mask_done
    LSR A
    LSR A
    LSR A
    AND #$03
    TAY
    LDA FireHorizontalBits,Y
    BNE @merge
@left_edge:
    LDA #$08
@merge:
    ORA $00
    STA $00
@mask_done:
    LDA $00
    STA $03D3
    LDY $FDE8,X
    LDA $03AF
    STA $04A0,Y
    CLC
    ADC #$08
    BCC @right_ok
    LDA #$FF
@right_ok:
    STA $04A2,Y
    LDA $03BA
    STA $04A1,Y
    CLC
    ADC #$08
    STA $04A3,Y
    RTS
@native:
    LDX $0B
    JSR $F3CC
    JMP $E4A8

FireHorizontalBits:
    .db $00,$01,$03,$07
FireVerticalBits:
    .db $10,$30,$70,$F0

; Native fireballs move by exactly +/-4 pixels with no fractional X change.
; Preserve the generic path for unusual velocities and all other objects.
FastFireballXMove:
    LDA $3D,X
    CMP #$40
    BEQ @right
    CMP #$C0
    BNE @native
    LDA $8B,X
    SEC
    SBC #$04
    STA $8B,X
    BCS @done
    DEC $6F,X
@done:
    RTS
@right:
    LDA $8B,X
    CLC
    ADC #$04
    STA $8B,X
    BCC @done
    INC $6F,X
    RTS
@native:
    ; Only the generic mover needs to load the owner's fractional X.
    JMP $FFF2

; Probe 26 in mode 0 has fixed offsets (+4,+8). The caller needs the tile
; and fireball state, not the generic probe's temporary/fraction outputs.
FastFireballBackground:
    LDA $CB,X
    CMP #$18
    BCC @air
    LDA $93,X
    CLC
    ADC #$04
    STA $05
    LDA $77,X
    ADC #$00
    LSR A
    LDY $05
    LDA ColumnNibble,Y
    BCC @page_zero
    ORA #$D0
@page_zero:
    STA $06
    LDA #$05
    STA $07
    LDA $CB,X
    CLC
    ADC #$08
    AND #$F0
    SEC
    SBC #$20
    TAY
    LDA ($06),Y
    BEQ @air
    JSR $E42D
    BEQ @air
    LDA $5E,X
    BMI @explode
    LDA $0142,X
    BNE @explode
    LDA #$FD
    STA $5E,X
    LDA #$01
    STA $0142,X
    LDA $CB,X
    AND #$F8
    STA $CB,X
    RTS
@air:
    LDA #$00
    STA $0142,X
    RTS
@explode:
    LDA #$80
    STA $2C,X
    LDA #$02
    STA $FF
    RTS

FastFireballEnemyCollision:
    LDA $09
    LSR A
    BCS @none
    LDA $0F
    ORA $10
    ORA $11
    ORA $12
    ORA $13
    BEQ @none
    JMP $D7FA
@none:
    ; Geometry and background already leave X on this fireball.
    RTS
    .db $EA,$EA

; A fully visible object has exactly zero offscreen bits regardless of its
; object class. This common case avoids the native eight-entry edge tables.
FastOffscreenBits:
    STA $01
    LDA $A7,X
    CMP #$01
    BNE @native
    LDA $C3,X
    CMP #$E0
    BCS @native
    LDA $8B,X
    SEC
    SBC $071C
    STA $00
    LDA $6F,X
    SBC $071A
    BNE @native
    LDA $00
    SEC
    SBC #$01
    CMP #$E7
    BCS @native
    STX $04
    LDY $01
    LDA #$00
    STA $00
    STA $03D0,Y
    LDX $0B
    RTS
@native:
    SEC
    JSR $F456
    JMP $F3F7

; Bank 1's exact terrain exit discards the mapped worker return and
; restores bank 6 via RestoreNativeBank before reaching this entry.
ExactTerrainReturn:
    PLP
    LDA #$00
    RTS
    .db $EA

; Same collision-buffer probe as $E654, with the page/column pointer resolved
; directly. Keep all scratch outputs, returned registers and tile rules.
FastBlockProbe:
    PHA
    STY $04
    LDA $E614,Y
    CLC
    ADC $8B,X
    STA $05
    LDA $6F,X
    ADC #$00
    LSR A
    LDY $05
    LDA ColumnNibble,Y
    BCC @page_zero
    ORA #$D0
@page_zero:
    STA $06
    LDA #$05
    STA $07
    LDY $04
    LDA $C3,X
    CLC
    ADC $E630,Y
    AND #$F0
    SEC
    SBC #$20
    STA $02
    TAY
    LDA ($06),Y
    STA $03
    LDY $04
    PLA
    BNE @horizontal
    LDA $C3,X
    JMP @fraction
@horizontal:
    LDA $8B,X
@fraction:
    AND #$0F
    STA $04
    LDA $03
    RTS

ColumnNibble:
    .db $00,$00,$00,$00,$00,$00,$00,$00,$00,$00,$00,$00,$00,$00,$00,$00
    .db $01,$01,$01,$01,$01,$01,$01,$01,$01,$01,$01,$01,$01,$01,$01,$01
    .db $02,$02,$02,$02,$02,$02,$02,$02,$02,$02,$02,$02,$02,$02,$02,$02
    .db $03,$03,$03,$03,$03,$03,$03,$03,$03,$03,$03,$03,$03,$03,$03,$03
    .db $04,$04,$04,$04,$04,$04,$04,$04,$04,$04,$04,$04,$04,$04,$04,$04
    .db $05,$05,$05,$05,$05,$05,$05,$05,$05,$05,$05,$05,$05,$05,$05,$05
    .db $06,$06,$06,$06,$06,$06,$06,$06,$06,$06,$06,$06,$06,$06,$06,$06
    .db $07,$07,$07,$07,$07,$07,$07,$07,$07,$07,$07,$07,$07,$07,$07,$07
    .db $08,$08,$08,$08,$08,$08,$08,$08,$08,$08,$08,$08,$08,$08,$08,$08
    .db $09,$09,$09,$09,$09,$09,$09,$09,$09,$09,$09,$09,$09,$09,$09,$09
    .db $0A,$0A,$0A,$0A,$0A,$0A,$0A,$0A,$0A,$0A,$0A,$0A,$0A,$0A,$0A,$0A
    .db $0B,$0B,$0B,$0B,$0B,$0B,$0B,$0B,$0B,$0B,$0B,$0B,$0B,$0B,$0B,$0B
    .db $0C,$0C,$0C,$0C,$0C,$0C,$0C,$0C,$0C,$0C,$0C,$0C,$0C,$0C,$0C,$0C
    .db $0D,$0D,$0D,$0D,$0D,$0D,$0D,$0D,$0D,$0D,$0D,$0D,$0D,$0D,$0D,$0D
    .db $0E,$0E,$0E,$0E,$0E,$0E,$0E,$0E,$0E,$0E,$0E,$0E,$0E,$0E,$0E,$0E
    .db $0F,$0F,$0F,$0F,$0F,$0F,$0F,$0F,$0F,$0F,$0F,$0F,$0F,$0F,$0F,$0F

SwapScore:
    LDA #$01
    STA $C000
    JSR $C900
    JMP RestoreNativeBank

Hook_Floatey:
    LDA $EE
    CMP #$02
    BCC @flt_pair_a
    AND #$01
    STA $EE
    TYA
    PHA
    JSR SwapScore
    PLA
    TAY
    JSR @flt_award
    JSR SwapScore
    JMP @flt_done
@flt_pair_a:
    JSR @flt_award
@flt_done:
    LDX $0B
    JMP $835D
@flt_award:
    CPY #$0B
    BEQ @flt_life
    JMP $834A
@flt_life:
    JMP $8341

UpdateCHR_And_PPU:
    LDA $076D
    STA $2000
    LDA $E2
    CMP #$01
    BNE @chr_title
   
    LDA $6241
    STA $D002
   
    LDA $6242
    STA $D003
    RTS
@chr_title:
    LDA #$02
    STA $D002
    LDA #$03
    STA $D003
    RTS


; The original reset deliberately preserves $0170..$01FF (stack page).
; These sprite offsets therefore need explicit cold/warm reset values.
ColdBootDisplayInit:
    STA $4011
    JSR InitDisplay_4P
    LDA #$00
    STA $6240
    RTS

InitDisplay_4P:
    LDX #$03
    LDA #$64
@init_oam:
    STA $01C8,X
    SEC
    SBC #$20
    DEX
    BPL @init_oam
    LDA #$1F
    STA $01C6
    LDA #$5F
    STA $01C7
    LDA #$00
    STA $623C
    CLC
    JMP InitFireballContext

InitGame_4P:
    JSR InitDisplay_4P
    LDA #$00
    LDX #11
@clr_sc:
    STA $07CB,X
    DEX
    BPL @clr_sc
    LDX #$01
@clr_ig:
    STA $0754,X
    STA $0766,X
    STA $0184,X
    STA $01B8,X
    DEX
    BPL @clr_ig

    LDA #$02
    STA $075A
    LDX $076F
    LDA InitStatusB,X
    STA $075B
    LDA InitStatusT,X
    STA $01AE
    STA $01C4
    LDA InitStatusP,X
    STA $01AF
    STA $01C5
    JMP $80E7

InitStatusB:
    .db $FF, $02, $02, $02
InitStatusT:
    .db $FF, $FF, $02, $02
InitStatusP:
    .db $FF, $FF, $FF, $02

Hook_Task2End:
    INC $E3
    LDA $076F
    CMP #$02
    BCC @hte_done
    JSR InitPairB
    LDA #$00
    STA VRAM_COLUMN_OFFSET
    LDY $0300
    CPY #$70
    BCS @hte_done
    JMP CopyHudPackets
@hte_done:
    RTS

InterWrap:
    JSR $F1E0
    LDA $076F
    CMP #$02
    BCC @iw_rts

    LDX #15
    CMP #$03
    BCC @cp_icon
    LDX #31
@cp_icon:
    LDA $8FE0,X
    STA $0254,X
    DEX
    BPL @cp_icon
@iw_rts:
    RTS

; InterData in Bank 4 at $8FE0

InterTxt:
    CPY #$34
    BNE @chk_inter
    LDA $076F
    BNE @it_multi
    LDX #$0B
    LDA #$24
@blank_l:
    STA $0321,X
    DEX
    BPL @blank_l
    BMI @it_exit
@it_multi:
    CMP #$02
    BCC @it_exit
    JSR CopyHudPackets
    JMP $867E
@chk_inter:
    CPY #$28
    BNE @it_exit
    LDA $076F
    CMP #$02
    BCC @it_exit
    LDX #$00
    JSR AppOneInter
    LDA $076F
    CMP #$03
    BCC @it_exit
    LDX #$01
    JSR AppOneInter
@it_exit:
    LDA #$00
    STA $0301,Y
    JMP $867E

CopyHudPackets:
    LDA #$03
    STA $C000
    JSR $C900
    LDA #$06
    STA $C000
    LDA #$00
    RTS

AppOneInter:
    TXA
    ORA #$22
    STA $0301,Y
    LDA InterLo,X
    STA $0302,Y
    LDA $01AE,X
    CLC
    ADC #$01
    CMP #$0A
    BCC @ld_ok
    LDA #$09
@ld_ok:
    PHA
    INY
    INY
    LDX #$00
@air_l:
    LDA InterLivesTemplate,X
    STA $0301,Y
    INY
    INX
    CPX #$06
    BNE @air_l
    PLA
    STA $0301,Y
    INY
    RTS

InterLo:
    .db $CD, $4D

InterLivesTemplate:
    .db $06, $24, $24, $29, $24, $24

Hook_OutputNumbers:
    CLC
    ADC #$01
    AND #$0F
    CMP #$06
    BCS @exit
    LDY $0300
    CPY #$70
    BCS @exit
    TAX
    LDA $01C8
    CMP #$44
    BEQ @pair_b
    LDA $076F
    BNE @ok
    TXA
    LSR A
    BCC @exit
@ok:
    TXA
    JMP $8D43
@pair_b:
    CPX #$05
    BCS @ok
    TXA
    BEQ @ok
    LDA $076F
    CMP #$03
    BCS @pb_go
    TXA
    LSR A
    BCC @exit
@pb_go:
    TXA
    JSR $8D43
    LDX $02
    LDA $0302,X
    CLC
    ADC #$40
    STA $0302,X
@exit:
    RTS

CheckLeashAndScroll:
    ; The native caller consumes only C before overwriting A and scratch.
    ; Stop as soon as any living actor is inside the native $50 margin.
    LDX #$01
@cl_chk:
    LDA $075A,X
    BMI @nx_a
    LDA $8B,X
    SEC
    SBC $071C
    CMP #$50
    BCC @cl_done
@nx_a:
    LDA $01AE,X
    BMI @nx_b
    LDA $017E,X
    SEC
    SBC $071C
    CMP #$50
    BCC @cl_done
@nx_b:
    DEX
    BPL @cl_chk
    SEC
@cl_done:
    LDX $EE
    RTS

PlayerDeath_4P:
    LDA #$03
    STA $C000
    JSR $D500
    JSR RestoreNativeBank

@pd_eval:
    LDA $075A
    AND $075B
    BPL @pd_live
    LDA $076F
    CMP #$02
    BCC @pd_over
    LDA $01AE
    AND $01AF
    BPL @pd_live
@pd_over:
    LDA #$00
    STA $E3
    LDA #$03
    STA $E2
    RTS
@pd_live:
    JSR $99D7
    INC $0757
    LDA #$00
    STA $DF
    JMP $9091

; The two feet use X+3 and X+12 at the same height. When the first probe's
; low column offset is below seven, the second addresses the same tile.
CachedSecondFootProbe:
    LDA $05
    AND #$0F
    CMP #$07
    BCS @native
    PHP
    LDA $05
    CLC
    ADC #$09
    STA $05
    PLP
    INY
    SEC
    LDA $03
    RTS
@native:
    JMP $E64C

FastVRAMColumnGate:
    LDA #$01
    STA $C000
    JSR $D500
    LDA #$06
    STA $C000
    JMP $8CFF

SwapFireballContext:
RunResidentProjectilePass:
    LDA #$02
    STA $C000
    JSR $D300
    JMP RestoreNativeBank

InitFireballContext:
    LDA #$02
    STA $C000
    JSR $CD00
    JMP RestoreNativeBank

; Presentation-only sprite priority. Logical OAM is restored before game code.
RestoreSpritePriority:
    PHP
    PHA
    LDA $6213
    BEQ @clear_enemy_origins
    TXA
    PHA
    TYA
    PHA
    LDA #$03
    STA $C000
    JSR $C000
    LDA #$06
    STA $C000
    PLA
    TAY
    PLA
    TAX
    LDA #$00
    STA $6213
@clear_enemy_origins:
    ; No exchange leaves A zero and X/Y untouched.
    STA $6220
    STA $6221
    STA $6222
    STA $6223
    STA $6224
    STA $6225
    PLA
    PLP
    JMP $8000

PrepareSpritePriority:
    ; The interrupted main thread only executes JMP $FFEF. Its A/P are
    ; restored by the native NMI epilogue; no X/Y value is consumed afterward.
    LDA #$03
    STA $C000
    JSR $C600
    JMP RestoreNativeBank
    ; Preserve the following entry address after moving the padding off
    ; the executed path.
    .db $EA,$EA,$EA

FastEnemyRelativeGate:
    LDA #$02
    STA $C000
    JSR $D700
    STX $C000
    LDX $0B
    RTS


NativePlayerPaletteGate:
    LDA #$01
    STA $C000
    JSR $DD80
    PHA
    LDA #$06
    STA $C000
    PLA
    RTS

; Continue the original two-player firebar loop, then test extra actors once.
FirebarExtraTail:
FirebarNativeInjury:
    JSR RestoreNativeBank
    JSR $DA85
    LDA #$03
    STA $C000
    RTS
    .dsb 12,$EA

; Keep the classifier exact while moving its leaf implementation out of the
; fixed bank. Preserve all physical processor flags and its returned A/Y.
FastBrickClassifier:
    PHA
    LDA #$03
    STA $C000
    PLA
    JSR $DF00
    PHP
    PHA
    LDA #$06
    STA $C000
    PLA
    PLP
    RTS


; Called instead of native victory walk's final Mario call ($820F).
; Keep Mario last so the shared camera/text/finish flags retain their native
; producer. Every extra actor uses the exact same $81E3/$AF4F movement path.
VictoryWalkLastActor:
    LDA $076F
    LSR A
    BEQ VictoryWalkNativeLast
    JSR SwapPairs
    LDX #$01
    JSR $81E3
    DEX
    JSR $81E3
    JSR SwapPairs
    LDX #$00
VictoryWalkNativeLast:
    JMP $81E3
