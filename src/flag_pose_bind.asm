; Native pose-to-CHR mapper, with a cold branch for flag-specific markers.
; The normal path retains instruction timing and its original table address.
.org $F7B7
    LDA $045D,X
    LSR A
    LSR A
    LSR A
    CMP #$1A
    BCC NormalPose
    JMP FlagPoseAttributes
NormalPose:
    STA $00
    LDA $E5,X
    CMP #$02
    BNE @normal
    LDA $0711,X
    BEQ @fire
    LDA #$1A
    STA $00
@fire:
    LDA $00
    CLC
    ADC #$1A
    STA $00
@normal:
    LDA $00
    CLC
    ADC RemapBaseBank,X
    STA $01C6,X
    RTS
.pad $F7E7,$EA
RemapBaseBank:
    .db $08,$48
