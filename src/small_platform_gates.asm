; Run the native contact path for the extra pair without moving or drawing
; the shared platform a second time.
.org $FDC0
    LDA #$06
    STA $C000
    JSR $F3E1
    LDY #$01
    JSR $C9D5
    LDY #$00
    JSR $C9D5
    JMP $8469

