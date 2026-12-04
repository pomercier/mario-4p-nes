; Floating rewards run in physical pair A. Exchange both score and lives so
; deferred 1UP/stomp rewards update the physical extra owner, then restore.
.org $C900
ExchangeRewardContext:
    LDA $623D
    EOR #$01
    STA $623D
    LDA $01C8
    EOR #$40
    STA $01C8
    LDA $01C9
    EOR #$40
    STA $01C9
    LDX #$0B
RewardScoreByte:
    LDA $07DD,X
    TAY
    LDA $07CB,X
    STA $07DD,X
    TYA
    STA $07CB,X
    DEX
    BPL RewardScoreByte
    LDX #$01
RewardLifeByte:
    LDA $075A,X
    LDY $01AE,X
    STA $01AE,X
    TYA
    STA $075A,X
    DEX
    BPL RewardLifeByte
    RTS
