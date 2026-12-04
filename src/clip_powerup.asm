; Four-sprite objects allocate two rows. Use the native mask shifts and
; return registers even when the nonexistent third row would be clipped.
.org $D859
    LDA $03D2
    LSR A
    LSR A
    LSR A
    BCC LeftColumn
    TAX
    LDA #$04
    JSR HideColumn
LeftColumn:
    LSR A
    BCC BottomRow
    TAX
    LDA #$00
    JSR HideColumn
BottomRow:
    LSR A
    LSR A
    BCC Done
    TAX
    LDA #$10
    CLC
    ADC $EB
    TAY
    TXA
Done:
    RTS
HideColumn:
    CLC
    ADC $EB
    TAY
    JSR $EE39
    TXA
    RTS
