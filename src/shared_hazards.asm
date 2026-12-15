; Bank3. Same firebar contact samples as native CEEF: big standing uses
; Y+0,+12,+24, whose radius7 union is [-7,+31]; small/crouched [17,+31].
; No bar geometry, animation, sprite allocation or world movement is repeated.
.org $D900
ExtraFirebarContacts:
.if FAST_FIREBAR_CULL
    ; Caller already checked $06 < $F0 and (FirebarHitMask & $0C) != 0 in A!
    LDX #$00
    CMP #$08
    BCC ExtraFirebarActor
    INX
.else
    LDA $06
    CMP #$F0
    BCS ExtraFirebarDone
    LDX #$00
    LDA $076F
    CMP #$03
    BCC ExtraFirebarActor
    INX
.endif
ExtraFirebarActor:
    LDA $DF
    BNE ExtraFirebarDone
.if CACHED_FIREBAR_WINDOWS
    LDA $07
    SEC
    SBC FirebarExtraY,X
    CMP FirebarExtraWidth,X
    BCS ExtraFirebarNext
    LDA FirebarExtraCenter,X
    STA $00
    LDA FirebarExtraBias,X
    SEC
    SBC $06
.else
    LDA $01AE,X
    BMI ExtraFirebarNext
    LDA $01B8,X
    BNE ExtraFirebarNext
    LDA $0180,X
    CMP #$01
    BNE ExtraFirebarNext
    LDA $0184,X
    BEQ ExtraFirebarSmall
    LDA $0194,X
    BNE ExtraFirebarSmall
    LDA $07
    SEC
    SBC $0182,X
    CLC
    ADC #$07
    CMP #$27
    BCS ExtraFirebarNext
    BCC ExtraFirebarHorizontal
ExtraFirebarSmall:
    LDA $07
    SEC
    SBC $0182,X
    SEC
    SBC #$11
    CMP #$0F
    BCS ExtraFirebarNext
ExtraFirebarHorizontal:
    LDA $017E,X
    SEC
    SBC $071C
    CLC
    ADC #$0C
    STA $00
    SEC
    SBC $06
    CLC
    ADC #$07
.endif
    CMP #$0F
    BCS ExtraFirebarNext
    TXA
    PHA
    STX $EE
    LDY #$01
    LDA $00
    CMP $06
    BCS ExtraFirebarDirection
    INY
ExtraFirebarDirection:
    STY $1E
.if RESIDENT_FIREBAR_INJURY
    JSR ExtraFirebarInjury
.else
    JSR ApplyExtraInjury
.endif
    PLA
    TAX
ExtraFirebarNext:
    DEX
.if FAST_FIREBAR_CULL
    BMI ExtraFirebarDone
    LDA FirebarHitMask
    AND #$04
    BNE ExtraFirebarActor
.else
    BPL ExtraFirebarActor
.endif
ExtraFirebarDone:
    LDX #$FF
    RTS

.if RESIDENT_FIREBAR_INJURY
; The native injury changes only the target's form, immunity, task and
; velocity. The shared palette worker already reads Mario/Luigi in physical
; order. Preserve the native swap handoff for a pending room transition.
ExtraFirebarInjury:
    LDA $E3
    BEQ FirebarInjuryNative
    LDA $01B6,X
    BNE FirebarInjuryDone
    LDA $0184,X
    BEQ FirebarInjurySmall
    LDA #$00
    STA $0184,X
    LDA #$08
    STA $01B6,X
    ASL A
    STA $FF
    JSR ExtraFirebarPaletteGate
    LDA #$0A
    LDX $EE
    JMP FirebarInjuryCommit
FirebarInjurySmall:
    ; Lethal contact goes through the same mapped native death entry.
    JMP FirebarInjuryNative
    .dsb 12,$EA
FirebarInjuryCommit:
    STA $0170,X
    LDA #$01
    STA $0176,X
    LDA #$FF
    STA $DF
    LDA #$00
    STA $076A
FirebarInjuryDone:
    RTS
FirebarInjuryNative:
    JMP ApplyExtraInjury
.endif
