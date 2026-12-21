; Bank 3, called while the extra player pair occupies the native registers.
; Reuse native landing/carry code without updating the shared platform twice.
.org $D800
ExtraPlatformContact:
    LDX $0B
    LDA $03A1,X
    PHA
    LDA $03A7,X
    PHA
.if SMALL_PLATFORM_CONTACTS
    LDA $16,X
    CMP #$2B
    BCS ExtraSmallPlatform
.endif
    JSR $8453
    ; Type29 falls only while occupied; Type2A (cloud lift) starts moving right
    ; once any actor stands on it. Native A has already run movement; handle
    ; Pair B occupancy here without duplicating a physics step.
    LDX $0B
    LDA $03A1,X
    AND $03A7,X
    BMI ExtraPlatformCarry
    LDA $16,X
    CMP #$2A
    BNE @check29
    LDA #$10
    STA $3F,X
    BNE ExtraPlatformCarry
@check29:
    CMP #$29
    BNE ExtraPlatformCarry
    TSX
    LDA $0101,X
    AND $0102,X
    BPL ExtraPlatformCarry
    LDX $0B
    JSR $E01B
ExtraPlatformCarry:
    LDX $0B
    LDA $8D,X
    SEC
    SBC $6260,X
    STA $00
    LDY #$01
    JSR $8461
    LDY #$00
    JSR $8461
RestorePlatformContacts:
    LDX $0B
    PLA
    STA $03A7,X
    PLA
    STA $03A1,X
    RTS


.if SMALL_PLATFORM_CONTACTS
ExtraSmallPlatform:
    ; Test contact against the position used by the native pair, then carry
    ; the extra actors to the platform's new position.
    LDA $C5,X
    PHA
    LDA $6268,X
    STA $C5,X
    JSR $FDC0
    LDX $0B
    PLA
    STA $C5,X
    LDY #$01
    LDA $03A7,X
    JSR CarrySmallPlatform
    LDY #$00
    LDA $03A1,X
    JSR CarrySmallPlatform
    JMP RestorePlatformContacts

CarrySmallPlatform:
    BEQ SmallPlatformReturn
    LSR A
    LDA #$00
    ROR A
    CLC
    ADC $C5,X
    STA $0E
    LDA $A9,X
    CMP #$01
    BNE SmallPlatformReturn
    LDA $075A,Y
    BMI SmallPlatformReturn
    LDA $0C,Y
    CMP #$0B
    BEQ SmallPlatformReturn
    LDA $0E
    SEC
    SBC #$20
    STA $C3,Y
    LDA $A9,X
    SBC #$00
    STA $A7,Y
    LDA #$00
    STA $56,Y
    STA $0439,Y
SmallPlatformReturn:
    RTS
.endif
