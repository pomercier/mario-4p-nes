; Bank 2. Life counters stay in the active player pair; coin tallies are
; always resident. The same sprite offset identifies the coin digit owner.
.org $DB00
AwardResidentCoin:
    LDA $01C8
    AND #$40
    BEQ AwardNativeCoin
    INC $01B0,X
    LDA $01B0,X
    CMP #$64
    BNE CoinTallyDone
    LDA #$00
    STA $01B0,X
    BEQ CoinTallyExtraLife
AwardNativeCoin:
    INC $075E,X
    LDA $075E,X
    CMP #$64
    BNE CoinTallyDone
    LDA #$00
    STA $075E,X
CoinTallyExtraLife:
    INC $075A,X
    LDA #$40
    STA $FE
CoinTallyDone:
    RTS
