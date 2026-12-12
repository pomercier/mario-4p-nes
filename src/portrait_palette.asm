; Bank 1: reuse the native palette packet producer. During screen setup or
; an intermission write neutral portrait colors; the native cache records
; them, so the normal gameplay refresh restores any Fire palette.
.org $C93E
    LDA $E3
    CMP #$03
    BEQ @gameplay
    LDA #$00
    TAY
    JMP $DDB4
@gameplay:
    LDA $01C8
    JMP $DDA4
