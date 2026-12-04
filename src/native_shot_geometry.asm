; Bank 2 remains mapped from native flight through this geometry pass.
; The mapper caller leaves the same native state for terrain and drawing.
.org $C800
NativeShotGeometry:
    LDY $CB,X
    STY $03BA
    LDA $0492,X
    CMP #$07
    BNE NativeShotGeometryFallback
    LDA $AF,X
    CMP #$01
    BNE NativeShotGeometryFallback
    LDA $071A
    CMP #$FF
    BNE NativeShotCameraReady
    LDA $071C
    BMI NativeShotGeometryFallback
NativeShotCameraReady:
    LDA $93,X
    SEC
    SBC $071C
    STA $03AF
    LDA $77,X
    SBC $071A
    BNE NativeShotGeometryFallback
    LDA $DF00,Y
    LDY $03AF
    ORA $DE00,Y
    STA $00
    STA $03D3
    ; Even on non-collision updates the native pass returns the slot index
    ; in Y when the projectile clips offscreen before reaching the draw.
    LDY $FDE8,X
    LDA $09
    LSR A
    BCS NativeShotGeometryDone
    LDA $03AF
    STA $04A0,Y
    CLC
    ADC #$08
    BCC NativeShotRightReady
    LDA #$FF
NativeShotRightReady:
    STA $04A2,Y
    LDA $03BA
    STA $04A1,Y
    CLC
    ADC #$08
    STA $04A3,Y
NativeShotGeometryDone:
    RTS
NativeShotGeometryFallback:
.if DIRECT_SHOT_FALLBACK
    ; The same guards and Y projection have already run in this bank.
    LDX $0B
    JSR $F3CC
    JMP $E4A8
.else
    JMP NativeOldGeometry
.endif
