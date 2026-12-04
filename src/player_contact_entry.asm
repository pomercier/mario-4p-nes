; Inline DE01 for the dominant D97C caller. The other native callers
; keep their subroutine. Both exits retain the original register flags.
.org $CF0F
    LDA $03D0,Y
    CMP #$F0
    BCS BelowScreen
    LDA $00A7,Y
    SBC #$00
    BNE Continue
    LDA $00C3,Y
    CMP #$D0
Continue:
    JMP $D984
BelowScreen:
    RTS
