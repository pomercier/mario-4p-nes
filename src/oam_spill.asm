; Bank 3. The caller is the native fireball explosion renderer.
.org $D700
AllocateExplosionWithSpill:
    JSR $839C
    BIT $6240
    BVS SpillDone
    LDA $06DC
    CMP #$FC
    BNE SpillDone
    ; The descending recycler preserves the cursor after overflow.
    ; An ordinary allocation returns the same Y and cursor.
    CPY $074D
    BCC SpillDone
    BEQ SpillDone
    LDA $074D
    CMP #$88
    BCC SpillDone
    TXA
    PHA
    TYA
    PHA
    LDX #$04
FindFlightRecord:
    LDA $0200,Y
    CMP #$EF
    BCS NextFlightRecord
    LDA $0201,Y
    CMP $0153
    BEQ PreserveFlightRecord
NextFlightRecord:
    INY
    INY
    INY
    INY
    DEX
    BNE FindFlightRecord
    BEQ RestoreExplosionRegisters
PreserveFlightRecord:
    LDX $074D
    DEX
    DEX
    DEX
    DEX
    LDA $0200,Y
    STA $0200,X
    LDA $0201,Y
    STA $0201,X
    LDA $0202,Y
    STA $0202,X
    LDA $0203,Y
    STA $0203,X
ReserveSpillSlot:
    STX $074D
RestoreExplosionRegisters:
    PLA
    TAY
    PLA
    TAX
SpillDone:
    JMP $F5E8
