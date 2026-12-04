; Bank3. Full native $8D43..$8D87 status-number producer with conditional
; compact destinations. $8000 remains mapped, so all native tables are valid.
; All field values, owner contexts, score arithmetic and queue lengths stay native.
.org $CB00
CompactStatusNumbers:
    PHA
    ASL A
    TAY
    LDX $0300
    LDA #$20
    CPY #$00
    BNE CompactStatusHighReady
    LDA #$22
CompactStatusHighReady:
    STA $0301,X
    JSR CompactNumberAddress
    STA $0302,X
    LDA $8D1E,Y
    STA $0303,X
    STA $03
    STX $02
    PLA
    TAX
    LDA $8D29,X
    SEC
    SBC $8D1E,Y
    TAY
    LDX $02
.if RESIDENT_COIN_DIGITS
    ; These are the two native starting offsets of the two-digit coin
    ; fields. Keep the decimal worker's carry through the packet writes.
    PHP
    CPY #$16
    BEQ CompactCoinSlot
    CPY #$1C
    BNE CompactNativeDigitStart
CompactCoinSlot:
    LDA $01C8
    CMP #$44
    BCC CompactNativeDigitStart
    TYA
    CMP #$16
    BEQ CompactResidentCoinLeft
    LDY #$02
    BNE CompactResidentCoinDigit
CompactResidentCoinLeft:
    LDY #$00
CompactResidentCoinDigit:
    LDA $6200,Y
    STA $0304,X
    INX
    INY
    DEC $03
    BNE CompactResidentCoinDigit
    CPY #$02
    BNE CompactResidentCoinRightDone
    LDY #$18
    JMP CompactResidentCoinDone
CompactResidentCoinRightDone:
    LDY #$1E
CompactResidentCoinDone:
    PLP
    JMP CompactStatusEnd
CompactNativeDigitStart:
    PLP
.endif
CompactStatusDigit:
.if DIRECT_SCORE_READ
    JMP DIRECT_SCORE_READ
.else
    LDA $07D7,Y
    STA $0304,X
    INX
    INY
    DEC $03
    BNE CompactStatusDigit
.endif
CompactStatusEnd:
    LDA #$00
    STA $0304,X
    INX
    INX
    INX
    STX $0300
    RTS

CompactNumberAddress:
    LDA $E2
    CMP #$01
    BNE CompactNativeAddress
    LDA $076F
    CMP #$02
    BCC CompactNativeAddress
    LDA CompactNumberAddresses,Y
    CPY #$00
    BEQ CompactAddressDone
    CPY #$0A
    BCS CompactAddressDone
    ; The fixed native dispatcher still adds $40 for pairB. Return base-$20
    ; here so its unchanged relocation produces the second compact row (+$20).
    PHA
    LDA $01C8
    CMP #$44
    PLA
    BCC CompactAddressDone
    SEC
    SBC #$20
CompactAddressDone:
    RTS
CompactNativeAddress:
    LDA $8D1D,Y
    RTS
CompactNumberAddresses:
    .db $F0,$00,$42,$00,$50,$00,$4C,$00,$58,$00,$7B,$00
