; Direct pair-B score arithmetic and its existing HUD reader. Preserve
; the native pair context around the display packet, never exchange actors.
.org $7DE6
SelectedExtraTimeBonus:
    JSR $6300
    INC $62CF
    LDA $01C8
    PHA
    LDA #$44
    STA $01C8
    JSR $D3C5
    PLA
    STA $01C8
    DEC $62CF
    RTS
.if $ > $7E00
    .error "Selected extra time bonus exceeds controller reservation"
.endif
