; Bank 1. Normal gameplay enters pair B with task >=3. If pair B requests
; a room load, it changes the task to zero before the return swap. Carry
; its selectors into pair A's saved slots, so the subsequent swap leaves
; the request visible to the room loader.
.org $CA40
    LDA $E3
    BNE KeepEntranceSelectors
    LDA $E2
    CMP #$01
    BNE KeepEntranceSelectors
    LDA $0752
    ORA $0753
    BEQ KeepEntranceSelectors
    LDA $0752
    STA $01AC
    LDA $0753
    STA $01AD
KeepEntranceSelectors:
    RTS
