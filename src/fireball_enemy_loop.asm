; Keep the enemy cursor in X until the overlap test needs its box index.
; The overlap and injury routines still receive the original $01/$06 ABI.
.org $D7FA
    LDA $2C,X
    BEQ Finish
    BMI Finish
    LDY $FDE8,X
    STY $06
    LDX #$04
NextEnemy:
    LDA $0F,X
    BEQ Advance
    LDA $26,X
    AND #$20
    BNE Advance
    LDA $16,X
    CMP #$24
    BCC CheckGoomba
    CMP #$2B
    BCC Advance
CheckGoomba:
    CMP #$06
    BNE CheckOnscreen
    LDA $26,X
    CMP #$02
    BCS Advance
CheckOnscreen:
    LDA $03D9,X
    BNE Advance
    STX $01
    LDA $FDE2,X
    TAX
    JSR $E5A3
    BCC RestoreCursor
    LDX $0B
    LDA #$80
    STA $2C,X
    LDX $01
    LDA $EE
    STA $0157,X
    JSR $D85D
RestoreCursor:
    LDY $06
    LDX $01
Advance:
    DEX
    BPL NextEnemy
    STX $01
Finish:
    LDX $0B
    RTS
