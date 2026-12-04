; Exact EA88:EC35 preparation for type 6 with no Bowser graphics override.
; Batch walking rows in this bank; retain the native common path for other states.
.org $D900
PrepareGoombaGraphics:
    LDA $C5,X
    STA $02
    LDA $03AE
    STA $05
    LDA #$00
    STA $0109
    LDA $1E,X
    STA $03
    LDA $03C5,X
    ORA #$03
    STA $04
    LDA $26,X
    STA $ED
    AND #$1F
    STA $EC
    LDA #$06
    STA $EF
    LDA $ED
    AND #$20
    ORA $DF
    BNE GoombaFacingReady
    LDA $09
    AND #$08
    BNE GoombaFacingReady
    LDA $03
    EOR #$03
    STA $03
GoombaFacingReady:
    LDA $ED
    CMP #$02
    BCC GoombaWalkingPose
    LDA #$04
    STA $EC
    INC $02
    INC $02
    LDA $ED
    AND #$20
    BNE GoombaDefeatedPose
    DEC $02
    LDY $0B
    LDX #$8A
GoombaExtendedCheck:
    LDA $074D
    CMP #$84
    BCC GoombaNativeRows
    JMP $DF00
GoombaDefeatedPose:
    LDY $0B
    LDX #$54
    BNE GoombaExtendedCheck
.if FAST_GOOMBA_DRAW
GoombaNativeRows:
    LDA #$06
    SEC
    RTS
.endif
GoombaWalkingPose:
.if FAST_GOOMBA_DRAW
    ; Fast inline walking Goomba ($54 = $FC,$FC,$70,$71,$72,$73, $0109 = 0).
    ; Preserves 100% byte-for-byte identical OAM to FastEnemyRows ($D700).
    LDA #$18
    JSR $83A6
    STY $EB
    CPY #$E9
    BCC GoombaWalkFast
    LDX #$54
    JSR $D700
    LDY $EB
    JMP GoombaWalkDone
GoombaWalkFast:
    LDA #$F8
    STA $0200,Y
    STA $0204,Y
    LDA #$FC
    STA $0201,Y
    STA $0205,Y
    LDA $02
    CLC
    ADC #$08
    STA $0208,Y
    STA $020C,Y
    CLC
    ADC #$08
    STA $0210,Y
    STA $0214,Y
    LDA $05
    STA $020B,Y
    STA $0213,Y
    CLC
    ADC #$08
    STA $020F,Y
    STA $0217,Y
    LDA $03
    AND #$02
    BEQ GoombaAttrStore
    LDA #$40
GoombaAttrStore:
    ORA $04
    STA $0202,Y
    STA $020A,Y
    STA $020E,Y
    STA $0212,Y
    STA $0216,Y
    LDA $03
    AND #$02
    BNE GoombaWalkLeft
    LDA #$70
    STA $0209,Y
    LDA #$71
    STA $020D,Y
    LDA #$72
    STA $0211,Y
    LDA #$73
    STA $0215,Y
    BNE GoombaWalkDone
GoombaWalkLeft:
    LDA #$71
    STA $0209,Y
    LDA #$70
    STA $020D,Y
    LDA #$73
    STA $0211,Y
    LDA #$72
    STA $0215,Y
GoombaWalkDone:
    LDX $0B
    LDA #$06
    CLC
    RTS
.else
    LDX #$54
    LDA #$18
    JSR $83A6
    STY $EB
    JSR $D700
    LDX $0B
    LDY $EB
    LDA #$06
    CLC
    RTS
GoombaNativeRows:
    SEC
    RTS
.endif
