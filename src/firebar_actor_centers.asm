; Bank4 reclaimed status-number tail. Preserve X/Y (enemy slot).
; Derive the same right-sprite center from world state even when FC rows hide.
.org $8D62
FirebarActorCenters:
    LDA $8B
    SEC
    SBC $071C
    CLC
    ADC #$0C
    STA $04
    LDA $8C
    SEC
    SBC $071C
    CLC
    ADC #$0C
    STA $05
    RTS

.org $8D79
; Reusable native injury callback: caller supplied local EE and direction1E.
; Swap only on a confirmed contact, not for every rotating flame point.
ApplyExtraInjury:
    JSR SwapPairs
    JSR $DA83
    JSR SwapPairs
    LDA #$03
    STA $C000
    RTS

