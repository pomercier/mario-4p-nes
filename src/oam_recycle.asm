; Bank 4. The descending fallback enters with C clear from CMP #$84.
.org $8017
RecycleDown:
    LDA #$9D
    SBC $EB
    TAY
    BIT $06DC
    BVS KeepLowerBound
    ; A low-origin frame needs a cursor for its first allocation.
    STY $074D
    RTS
KeepLowerBound:
    ; The renderer still receives the recycled window. Preserve the
    ; high-origin frame's already occupied range for the NMI cleanup.
    CLV
    RTS

RecycleUp:
    LDY #$C0
    TYA
    CLC
    ADC $EB
    RTS

.org $809C
OverflowUp:
    BNE RecycleUp
    LDA #$FE
    STA $074D
    LDA #$00
    CLC
    RTS
