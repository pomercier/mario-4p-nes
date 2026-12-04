; Inputs, working bytes and output registers match the native step.
.org HORIZONTAL_ENTRY
.if EXTRA_HORIZONTAL_FRACTION
; Both native player movement entries have bank 6 mapped. Enemy and shot
; movement keeps the shared $BF3D entry, independent of the active pair.
    LDA $070D,X
    BNE HorizontalDone
    BIT $01C8
    BVS MoveHorizontal
    JMP $BF3D
HorizontalDone:
    RTS
.endif
MoveHorizontal:
    LDA $3D,X
    ASL A
    ASL A
    ASL A
    ASL A
    STA $01
    LDY #$00
    LDA $3D,X
    BEQ NoHorizontalMotion
    LSR A
    LSR A
    LSR A
    LSR A
    CMP #$08
    BCC IntegerReady
    ORA #$F0
    DEY
IntegerReady:
    STA $00
    STY $02
    LDA HORIZONTAL_FRACTION,X
    CLC
    ADC $01
    STA HORIZONTAL_FRACTION,X
    PHP
    LDA $8B,X
    ADC $00
    STA $8B,X
    TYA
    ADC $6F,X
    STA $6F,X
    PLP
    LDA $00
    ADC #$00
    RTS
NoHorizontalMotion:
    ; A, Y and the carry are already zero. Position and subpixel stay intact.
    STA $00
    STA $02
    CLV
    RTS
