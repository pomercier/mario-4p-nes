; Bank 6. A flame point has radius seven in each axis. The native
; standing samples at Y, Y+12 and Y+24 cover a contiguous interval.
; Preserve wrapped 8-bit coordinates, actor order and native injury checks.
.org $CEEF
    LDA $06
    CMP #$F0
    BCS $CF4E
    LDA $04,X
    SEC
    SBC $06
    CLC
    ADC #$07
    CMP #$0F
    BCS $CF4E
    LDA $E5,X
    BEQ SmallFirebarTarget
    LDA $045B,X
    BNE SmallFirebarTarget
    LDA $07
    SEC
    SBC $C3,X
    CLC
    ADC #$07
    CMP #$27
    BCC $CF30
    BCS $CF4E
SmallFirebarTarget:
    LDA $07
    SEC
    SBC $C3,X
    SEC
    SBC #$11
    CMP #$0F
    BCC $CF30
    BCS $CF4E
