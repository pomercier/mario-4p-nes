; Bank 4, replaces the native status-number producer's own body.
; Immediate score awards return to bank-3 C800 after BBFB. Preserve that
; mapping; ordinary native callers arrive with bank 6 selected.
.org $8D43
CompactStatusGate:
    PHA
    LDA $C000
    CMP #$AD
    BEQ CompactStatusAlreadyMapped
    LDA #$03
    STA $C000
    PLA
    JSR $CB00
    PHP
    PHA
    LDA #$06
    STA $C000
    PLA
    PLP
    RTS
CompactStatusAlreadyMapped:
    PLA
    JMP $CB00
