; Bank 3. Keep geometry, OAM allocation and per-point collision dispatch
; in one PRG mapping. Reenter bank 6 only for the original injury routine.
.org $D900
RunFusedFirebar:
    LDA $8B
    SEC
    SBC $071C
    CLC
    ADC #$0C
    STA $04
    LDA $8C
    SEC
    SBC $071C
    CLC
    ADC #$0C
    STA $05
.if FAST_FIREBAR_CULL
    JSR $F3A6
    JSR $D6F0
    LDX $0B
    LDA FirebarHitMask
    BNE FirebarActiveBar
    JMP FirebarDrawOnly
FirebarActiveBar:
    JSR FirebarActiveOAM
FirebarActivePivot:
.else
.if CACHED_FIREBAR_WINDOWS
    JSR $D6F0
    LDX $0B
.endif
    JSR $F3A6
    JSR $83A4
.endif
    LDA $03B9
    STA $0200,Y
    STA $07
    LDA $03AE
    STA $0203,Y
    STA $06
    JSR FirebarPoint
    LDX $0B
    LDA $16,X
    CMP #$1F
    LDY #$04
    BCC FirebarRadiusReady
    LDY #$0A
FirebarRadiusReady:
    STY $ED
FirebarSegments:
    LDX $ED
    LDA FirebarRadiusIndex,X
    ORA $EF
    TAX
    LDA $ED
    CMP #$08
    BCS FirebarLongSegments
    LDA FirebarXAmplitude,X
    STA $01
    LDA FirebarYAmplitude,X
    BCC FirebarAmplitudeReady
FirebarLongSegments:
    LDA FirebarXAmplitude+$100,X
    STA $01
    LDA FirebarYAmplitude+$100,X
FirebarAmplitudeReady:
    STA $02
.if SIGNED_FIREBAR_AMPLITUDES
    LDX $EF
.else
    LDA $EF
    LSR A
    LSR A
    LSR A
    TAX
    LDA FirebarDirectionBits,X
    STA $03
    LDX $EF
.endif
    JSR DrawFirebarSegment
    DEC $ED
    BPL FirebarSegments
    LDX $0B
    RTS

DrawFirebarSegment:
.if FAST_FIREBAR_CULL
    STA $02
    LDA FirebarOamStep
    BEQ FirebarSegWrap
    CLC
    ADC FirebarOamY
    STA FirebarOamY
    TAY
FirebarSegOamReady:
.else
    JSR $83A4
.endif
    LDA $01
.if SIGNED_FIREBAR_AMPLITUDES
    BMI FirebarLeftOfPivot
    CLC
    ADC $03AE
    STA $0203,Y
    STA $06
    BCS FirebarHideSegment
    BCC FirebarCheckY
FirebarLeftOfPivot:
    CLC
    ADC $03AE
    STA $0203,Y
    STA $06
    ; Native amplitudes have magnitude at most 88. The unsigned pixel
    ; distance reaches 89 precisely when this addition crosses zero.
    BCC FirebarHideSegment
.else
    LSR $03
    BCS FirebarPositiveX
    EOR #$FF
    ADC #$01
FirebarPositiveX:
    CLC
    ADC $03AE
    STA $0203,Y
    STA $06
    CMP $03AE
    BCS FirebarRightDistance
    LDA $03AE
    SEC
    SBC $06
    CMP #$59
    BCS FirebarHideSegment
    BCC FirebarCheckY
FirebarRightDistance:
    ; The comparison selected this branch with A=$06 and carry set.
    SBC $03AE
    CMP #$59
    BCS FirebarHideSegment
.endif
FirebarCheckY:
    LDA $03B9
    CMP #$F8
    BEQ FirebarStoreY
    LDA $02
.if !SIGNED_FIREBAR_AMPLITUDES
    LSR $03
    BCS FirebarPositiveY
    EOR #$FF
    ADC #$01
FirebarPositiveY:
.endif
    CLC
    ADC $03B9
    JMP FirebarStoreY
.if FAST_FIREBAR_CULL
FirebarSegWrap:
    JSR $83A4
    JMP FirebarSegOamReady
.endif
FirebarHideSegment:
    LDA #$F8
FirebarStoreY:
    STA $0200,Y
    STA $07
FirebarPoint:
    LDA $0153
    STA $0201,Y
    LDA $0154
    STA $0202,Y
    LDA $06
    CMP #$F0
    BCS FusedFirebarDone
.if FAST_FIREBAR_CULL
    LDA FirebarHitMask
    AND #$03
    BEQ FusedFirebarExtraPoint
    LDX #$00
    CMP #$02
    BCC FusedFirebarNativeActor
    INX
.else
    LDX #$01
.endif
FusedFirebarNativeActor:
    LDA $DF
    BNE FusedFirebarDone
.if CACHED_FIREBAR_WINDOWS
    LDA FirebarNativeBias,X
    SEC
    SBC $06
.else
    LDA $04,X
    SEC
    SBC $06
    CLC
    ADC #$07
.endif
    CMP #$0F
    BCS FusedFirebarNextNative
    LDA $E5,X
    BEQ FusedFirebarSmall
    LDA $045B,X
    BNE FusedFirebarSmall
    LDA $07
    SEC
    SBC $C3,X
    CLC
    ADC #$07
    CMP #$27
    BCS FusedFirebarNextNative
    BCC FusedFirebarContact
FusedFirebarSmall:
    LDA $07
    SEC
    SBC $C3,X
    SEC
    SBC #$11
    CMP #$0F
    BCS FusedFirebarNextNative
FusedFirebarContact:
    LDA $079A,X
    BNE FusedFirebarNextNative
    LDA $A7,X
    CMP #$01
    BNE FusedFirebarNextNative
    LDY #$01
    LDA $04,X
    CMP $06
    BCS FusedFirebarDirection
    INY
FusedFirebarDirection:
    STY $1E
    STX $EE
    JSR FirebarNativeInjury
    LDX $EE
FusedFirebarNextNative:
    DEX
.if FAST_FIREBAR_CULL
    BMI FusedFirebarExtraPoint
    LDA FirebarHitMask
    AND #$01
    BNE FusedFirebarNativeActor
.else
    BPL FusedFirebarNativeActor
.endif
FusedFirebarExtraPoint:
.if FAST_FIREBAR_CULL
    LDA FirebarHitMask
    AND #$0C
    BEQ FusedFirebarDone
    JMP ExtraFirebarContacts
.else
    LDA $076F
    LSR A
    BEQ FusedFirebarDone
    JMP ExtraFirebarContacts
.endif
FusedFirebarDone:
    LDX #$FF
    RTS

FirebarRadiusIndex:
    .db $00,$20,$40,$60,$80,$A0,$C0,$E0,$00,$20,$40
