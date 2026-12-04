; Exact native Goomba stomp/defeated transformations, while bank1 is mapped.
; The allocator guard in D900 retains native index-wrap handling.
.org $DF00
GoombaExtendedRows:
    LDA $ED
    AND #$20
    BEQ GoombaExtendedAllocate
    LDA #$01
    STA $0109
    LDA #$00
    STA $EC
GoombaExtendedAllocate:
    LDA #$18
    JSR $83A6
    STY $EB
    JSR $D700
    LDY $EB
    LDA $ED
    AND #$20
    BNE GoombaExtendedFlipped
    ; Stomped Goomba: paired horizontal halves, lower two rows flipped.
    LDA $0202,Y
    AND #$A3
    STA $0202,Y
    ORA #$40
    STA $0206,Y
    AND #$BF
    ORA #$80
    STA $020A,Y
    STA $0212,Y
    ORA #$40
    STA $020E,Y
    STA $0216,Y
    JMP GoombaExtendedDone
GoombaExtendedFlipped:
    ; Defeated Goomba: native attributes and native middle/bottom tile swap.
    LDA $0202,Y
    ORA #$80
    STA $0202,Y
    STA $0206,Y
    STA $020A,Y
    STA $020E,Y
    STA $0212,Y
    STA $0216,Y
    LDA $0209,Y
    TAX
    LDA $0211,Y
    STA $0209,Y
    TXA
    STA $0211,Y
    LDA $020D,Y
    TAX
    LDA $0215,Y
    STA $020D,Y
    TXA
    STA $0215,Y
GoombaExtendedDone:
    LDX $0B
    LDY $EB
    LDA #$06
    CLC
    RTS
