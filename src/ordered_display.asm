; Cold, presentation-only adapters in PRG bank 9.
; PortIdentity is the committed controller->identity map in resident WRAM.
; Do not exchange any actor fields, scores, lives or simulation state.

OrderedNativeHeader:
    TYA
    PHA
    LDX #$01
@port:
    LDY NativeOffsets,X
    LDA PortIdentity,X
    CMP #$04
    BCS @blank
    STX $00
    TAX
    LDA IdentityGlyph,X
    STA $0301,Y
    LDX $00
    JMP @next
@blank:
    LDA #$24
    PHA
    TXA
    PHA
    LDX #$0C
    PLA
    STA $00
    PLA
@erase:
    STA $0301,Y
    INY
    DEX
    BNE @erase
    LDX $00
@next:
    DEX
    BPL @port
    PLA
    TAY
    RTS

OrderedCompactHeader:
    ; The preceding native generator wrote packet geometry, attributes,
    ; timer and WORLD. Only replace each player's label and numeric data.
    TYA
    SEC
    SBC #$05
    STA $00
    LDA #$00
    STA $01
@port:
    LDX $01
    LDA CompactOffsets,X
    CLC
    ADC $00
    TAY
    STY $04
    LDA PortIdentity,X
    CMP #$04
    BCC @active
    LDA CompactWidths,X
    TAX
    LDA #$24
@blank:
    STA $0301,Y
    INY
    DEX
    BNE @blank
    JMP @next
@active:
    TAX
    STX $05
    LDA IdentityGlyph,X
    STA $0301,Y
    INY
    LDA ScoreOffsets,X
    TAX
    LDA #$05
    STA $06
@score:
    LDA $07C0,X
    STA $0301,Y
    INX
    INY
    DEC $06
    BNE @score
    LDA #$00
    STA $0301,Y
    ; Left and right fields have different native spacing.
    LDX $01
    LDA CoinOffsets,X
    CLC
    ADC $04
    TAY
    LDX $05
    CPX #$02
    BCS @extra
    LDA NativeCoinOffsets,X
    TAX
    LDA $07E0,X
    STA $0301,Y
    LDA $07E1,X
    JMP @coin_second
@extra:
    TXA
    SEC
    SBC #$02
    ASL A
    TAX
    LDA $6200,X
    STA $0301,Y
    LDA $6201,X
@coin_second:
    STA $0302,Y
@next:
    INC $01
    LDA $01
    CMP #$04
    BNE @port
    RTS

IdentityGlyph:
    .db $16,$15,$1D,$19
NativeOffsets:
    .db $03,$20
CompactOffsets:
    .db $03,$11,$25,$33
CompactWidths:
    .db $0D,$0C,$0D,$0C
ScoreOffsets:
    .db $1E,$24,$0C,$12
NativeCoinOffsets:
    .db $0D,$13
CoinOffsets:
    .db $0B,$09,$0B,$09

OrderedLifeText:
    ; The native producer generated one packet for each identity slot up
    ; to the highest active identity, hence at least as many as controllers.
    LDX #$00
@port:
    LDY LifeTextOffsets,X
    LDA #$24
    STA $0301,Y
    STA $0303,Y
    STA $0304,Y
    STX $00
    LDA PortIdentity,X
    CMP #$04
    BCS @next
    TAX
    CPX #$02
    BCS @extra
    LDA $075A,X
    JMP @life
@extra:
    LDA $01AC,X
@life:
    BMI @next
    CLC
    ADC #$01
    PHA
    LDA #$29
    STA $0301,Y
    PLA
    ; Preserve a two-digit life counter for every character.
    LDX #$00
@decimal:
    CMP #$0A
    BCC @digits
    SEC
    SBC #$0A
    INX
    CPX #$09
    BCC @decimal
    CMP #$0A
    BCC @digits
    LDA #$09
@digits:
    STA $0304,Y
    TXA
    BEQ @next
    STA $0303,Y
@next:
    LDX $00
    CPX $076F
    BEQ @done
    INX
    BNE @port
@done:
    RTS
LifeTextOffsets:
    .db $05,$23,$2D,$36
