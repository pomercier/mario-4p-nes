; Bank 2. The shared coin-removal path still cleared the collision cell but
; wrote its visual packet into $0355/$035F after the terrain queue moved.
; Append one native ten-byte metatile packet to the relocated terrain queue.
; The other native caller of $8AA8 uses the ordinary status queue and stays
; native. At most four coins can be collected in one game update.
.org $CB00
AppendCoinErase:
    PLA ; A saved by the bank gate before selecting bank 2.
    STA $03
    TYA
    PHA
    LDY $6100
    INY
    LDA $03
    JSR CoinEraseMetatile
    PHP
    TYA
    CLC
    ADC #$09
    STA $6100
    PLP
    PLA
    TAY
    STY $01
    JMP $F5E8 ; RestoreNativeBank returns directly to native $8A76.

; Native $8AA8:$8B18, with only its queue destination changed. Y is one
; more than the existing queue length, so its first byte lands at $6101.
CoinEraseMetatile:
    STX $00
    STY $01
    ASL A
    ASL A
    TAX
    LDY #$20
    LDA $06
    CMP #$D0
    BCC CoinEraseEvenPage
    LDY #$24
CoinEraseEvenPage:
    STY $03
    AND #$0F
    ASL A
    STA $04
    LDA #$00
    STA $05
    LDA $02
    CLC
    ADC #$20
    ASL A
    ROL $05
    ASL A
    ROL $05
    ADC $04
    STA $04
    LDA $05
    ADC #$00
    CLC
    ADC $03
    STA $05
    LDY $01
    LDA $8A4A,X
    STA $6103,Y
    LDA $8A4B,X
    STA $6104,Y
    LDA $8A4C,X
    STA $6108,Y
    LDA $8A4D,X
    STA $6109,Y
    LDA $04
    STA $6101,Y
    CLC
    ADC #$20
    STA $6106,Y
    LDA $05
    STA $6100,Y
    STA $6105,Y
    LDA #$02
    STA $6102,Y
    STA $6107,Y
    LDA #$00
    STA $610A,Y
    LDX $00
    RTS
