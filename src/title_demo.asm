; Bank 3. Use the original demo in solo and keep the two-controller
; choreography for multiplayer menu selections.
.org $D600
TitleDemo:
    LDX $0717
    LDA $076F
    BNE MultiplayerDemo
    LDA $0718
    BNE ReadSoloDemo
    INX
    INC $0717
    SEC
    LDA SoloDemoTimes,X
    STA $0718
    BEQ TitleDemoDone
ReadSoloDemo:
    LDA SoloDemoButtons,X
    STA $E0
    LDA #$00
    STA $E1
    JMP AdvanceDemo

MultiplayerDemo:
    LDA $0718
    BNE ReadMultiplayerDemo
    INX
    INC $0717
    SEC
    LDA $816F,X
    STA $0718
    BEQ TitleDemoDone
ReadMultiplayerDemo:
    LDA $8141,X
    STA $E0
    LDA $8158,X
    STA $E1
AdvanceDemo:
    DEC $0718
    CLC
TitleDemoDone:
    RTS
