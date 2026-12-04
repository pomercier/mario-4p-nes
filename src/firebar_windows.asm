; Prepare the two extra actors' contact windows once per fused bar.
.if FIREBAR_EXT_ONLY
.org $C4E2
PrepareFirebarExtra:
    LDX #$00
    CMP #$03
    BCC @ext_loop
    INX
@ext_loop:
    LDA #$00
    STA FirebarExtraWidth,X
    LDA $01AE,X
    BMI @ext_next
    LDA $01B8,X
    BNE @ext_next
    LDA $0180,X
    CMP #$01
    BNE @ext_next
    LDA $017E,X
    SEC
    SBC $071C
    CLC
    ADC #$0C
    STA FirebarExtraCenter,X
    CLC
    ADC #$07
    STA FirebarExtraBias,X
    BIT FirebarSafeY
    BPL @ext_calc
    SEC
    SBC FirebarSpanX
    CMP $01
    BCS @ext_next
@ext_calc:
    LDY #$0F
    LDA $0184,X
    BEQ @ext_sm
    LDA $0194,X
    BNE @ext_sm
    LDY #$27
@ext_sm:
    LDA $0182,X
    CPY #$27
    BEQ @ey0_tall
    CLC
    ADC #$11
    JMP @ey0_ready
@ey0_tall:
    SEC
    SBC #$07
@ey0_ready:
    STA FirebarExtraY,X
    BIT FirebarSafeY
    BVC @ext_hit
    STA $EB
    TYA
    CLC
    ADC $02
    STA $ED
    LDA $07
    SEC
    SBC $EB
    CMP $ED
    BCS @ext_next
@ext_hit:
    TYA
    STA FirebarExtraWidth,X
    LDA @ext_bits,X
    ORA FirebarHitMask
    STA FirebarHitMask
@ext_next:
    DEX
    BPL @ext_loop
    RTS
@ext_bits:
    .db $04,$08
.else
.org $D6F0
PrepareFirebarWindows:
.if FAST_FIREBAR_CULL
    LDA #$00
    STA FirebarHitMask
    LDA $DF
    BEQ @not_frozen
    RTS
@not_frozen:
    ; Exact angle-dependent bounding box using existing FirebarXAmplitude ($DB40) / FirebarYAmplitude ($DCA0).
    ; FirebarHitMask bits: $01=P1 (Mario), $02=P2 (Luigi), $04=P3 (Toad), $08=P4 (Peach).
    ; Scratch: FirebarSpanX=X_min, $01=SpanX(|tip_dx|+$0F), $02=|tip_dy|, FirebarSafeY=flags(N=SafeX,V=SafeY), $07=Y_max.
    LDX $0B
    LDY $EF
    LDA $16,X
    CMP #$1F
    BCC @short_tip
    LDA $DC80,Y
    STA $01
    LDA $DDE0,Y
    JMP @have_tip
@short_tip:
    LDA $DBC0,Y
    STA $01
    LDA $DD20,Y
@have_tip:
    STA $02
    LDA #$00
    STA FirebarSafeY
    LDA $01
    BMI @dx_neg
    CLC
    ADC $03AE
.if MODULAR_FIREBAR_SPAN
    BCC @dx_positive
    INC FirebarSafeY
@dx_positive:
.else
    BCS @win_ready
.endif
    LDA $03AE
    STA FirebarSpanX
    LDA $01
    BPL @x_safe
@dx_neg:
    CLC
    ADC $03AE
.if MODULAR_FIREBAR_SPAN
    BCS @dx_negative
    INC FirebarSafeY
@dx_negative:
.else
    BCC @win_ready
.endif
    STA FirebarSpanX
    LDA #$00
    SEC
    SBC $01
@x_safe:
    CLC
    ADC #$0F
    STA $01
.if MODULAR_FIREBAR_SPAN
    ; X and the collision subtraction are both modulo 256. The span stays
    ; contiguous across the seam. Clipped points can be emitted at $F8,
    ; so a bar crossing that seam still needs the unrestricted Y test.
    LDA FirebarSafeY
    ORA #$80
    STA FirebarSafeY
    LSR A
    BCS @win_ready
.else
    LDA #$80
    STA FirebarSafeY
.endif
    LDA $03B9
    CMP #$F8
    BEQ @win_ready
    LDA $02
    BMI @dy_neg
    CLC
    ADC $03B9
    BCS @win_ready
    STA $07
    BCC @y_safe
@dy_neg:
    CLC
    ADC $03B9
    BCC @win_ready
    LDA $03B9
    STA $07
    LDA #$00
    SEC
    SBC $02
    STA $02
@y_safe:
    LDA #$C0
    STA FirebarSafeY
@win_ready:
    ; Native Pair A (P2 X=1 -> bit $02, P1 X=0 -> bit $01)
    LDX #$01
@nat_loop:
    LDA $04,X
    CLC
    ADC #$07
    STA FirebarNativeBias,X
    LDA $079A,X
    BNE @nat_next
    LDA $A7,X
    CMP #$01
    BNE @nat_next
    BIT FirebarSafeY
    BPL @nat_hit
    LDA FirebarNativeBias,X
    SEC
    SBC FirebarSpanX
    CMP $01
    BCS @nat_next
    BIT FirebarSafeY
    BVC @nat_hit
    LDY #$0F
    LDA $E5,X
    BEQ @nat_sm
    LDA $045B,X
    BNE @nat_sm
    LDY #$27
@nat_sm:
    LDA $C3,X
    JSR @test_y
    BCS @nat_next
@nat_hit:
    LDA @nat_bits,X
    ORA FirebarHitMask
    STA FirebarHitMask
@nat_next:
    DEX
    BPL @nat_loop
    LDA $076F
    CMP #$02
    BCC @win_ret
    JMP $C4E2
@win_ret:
    RTS
@test_y:
    CPY #$27
    BEQ @y0_tall
    CLC
    ADC #$11
    JMP @test_y0
@y0_tall:
    SEC
    SBC #$07
@test_y0:
    STA $EB
    TYA
    CLC
    ADC $02
    STA $ED
    LDA $07
    SEC
    SBC $EB
    CMP $ED
    RTS
@nat_bits:
    .db $01,$02
.else
    LDA $DF
    BNE WindowsDone
    LDA $04
    CLC
    ADC #$07
    STA FirebarNativeBias
    LDA $05
    CLC
    ADC #$07
    STA FirebarNativeBias+1
    LDA $076F
    CMP #$02
    BCC WindowsDone
    LDX #$01
PrepareActorWindow:
    LDA #$00
    STA FirebarExtraWidth,X
    LDA $01AE,X
    BMI NextActorWindow
    LDA $01B8,X
    BNE NextActorWindow
    LDA $0180,X
    CMP #$01
    BNE NextActorWindow
    LDY #$0F
    LDA $0184,X
    BEQ SmallActorWindow
    LDA $0194,X
    BNE SmallActorWindow
    LDY #$27
    LDA $0182,X
    SEC
    SBC #$07
    JMP StoreActorWindow
SmallActorWindow:
    LDA $0182,X
    CLC
    ADC #$11
StoreActorWindow:
    STA FirebarExtraY,X
    TYA
    STA FirebarExtraWidth,X
    LDA $017E,X
    SEC
    SBC $071C
    CLC
    ADC #$0C
    STA FirebarExtraCenter,X
    CLC
    ADC #$07
    STA FirebarExtraBias,X
NextActorWindow:
    DEX
    BPL PrepareActorWindow
WindowsDone:
    RTS
.endif
.endif
