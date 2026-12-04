; Combine the native bubble relative coordinates and offscreen mask.
; Page-one masks are exact even for inactive Y=$F8 sentinel records.
; Every bubble movement and sprite-allocation/draw call remains native.
.org $CC00
BubbleGeometry:
.if !FAST_BUBBLE_PASS
    LDY $EE
    LDA $00A7,Y
    CMP #$01
    BNE BubbleGeometryNative
.endif
    LDA $C0,X
    CMP #$01
    BNE BubbleGeometryNative
.if BUBBLE_MASK_TABLES
    LDY $DC,X
BubbleVerticalWithY:
    STY $03BB
    LDA $DF00,Y
.else
    LDA $DC,X
    STA $03BB
    CMP #$E0
    BCC BubbleVerticalZero
    LSR A
    LSR A
    LSR A
    AND #$03
    TAY
    LDA BubbleVerticalBits,Y
    BNE BubbleVerticalReady
BubbleVerticalZero:
    LDA #$00
BubbleVerticalReady:
.endif
    STA $03D4
    LDA $A4,X
    SEC
    SBC $071C
    STA $03B0
    LDA $88,X
    SBC $071A
    BNE BubbleHorizontalNative
.if !FAST_BUBBLE_PASS
    LDA $071A
    CMP #$FF
    BNE BubbleCameraReady
    LDA $071C
    BMI BubbleHorizontalNative
.endif
BubbleCameraReady:
.if BUBBLE_MASK_TABLES
    LDY $03B0
    LDA $DE00,Y
    JMP BubbleMaskReady
.else
    LDA $03B0
    BEQ BubbleHorizontalLeft
    CMP #$E8
    BCC BubbleHorizontalZero
    LSR A
    LSR A
    LSR A
    AND #$03
    TAY
    LDA BubbleHorizontalBits,Y
    BNE BubbleMaskReady
BubbleHorizontalLeft:
    LDA #$08
    BNE BubbleMaskReady
BubbleHorizontalZero:
    LDA #$00
    BEQ BubbleMaskReady
.endif
BubbleHorizontalNative:
.if FAST_BUBBLE_EDGES
    JMP BubbleHorizontalEdges
.else
    TXA
    CLC
    ADC #$19
    TAX
    JSR $F456
    LSR A
    LSR A
    LSR A
    LSR A
.endif
BubbleMaskReady:
    ORA $03D4
    STA $03D4
.if THREAD_BUBBLE_PASS
    ; The direct mask path never changes X, and the sprite stage sets Y.
    CLC
    CLV
    JMP BubbleDrawSlot
.else
    LDX $0B
    LDY #$04
    CLC
    CLV
    RTS
.endif
BubbleGeometryNative:
    JSR $F38E
.if THREAD_BUBBLE_PASS
    ; The terminal native mask operation also returns the mask in A.
    JSR $F3D3
    JMP BubbleDrawSlot
.else
    JMP $F3D3
.endif
.if !BUBBLE_MASK_TABLES
BubbleHorizontalBits:
    .db $00,$01,$03,$07
BubbleVerticalBits:
    .db $10,$30,$70,$F0
.endif

.if FAST_BUBBLE_EDGES
; Native horizontal masks prefer the right edge when it contributes a
; nonzero mask. Resolve the same subtractions directly for bubble slots.
BubbleHorizontalEdges:
.if FUSED_BUBBLE_HORIZONTAL
    ; A is already the high byte of the bubble-minus-camera subtraction.
    ; Only the preceding page can still clip against a visible column.
    CMP #$FF
    BNE BubbleFarLeft
    LDA $03B0
    BEQ BubbleFarLeft
    EOR #$FF
    TAY
    LDA $D901,Y
    JMP BubbleMaskReady
BubbleFarLeft:
    LDA #$0F
    BNE BubbleMaskReady
.else
    LDA $071D
    SEC
    SBC $A4,X
    TAY
    LDA $071B
    SBC $88,X
    BNE BubbleLeftEdge
    TYA
    CMP #$38
    BCS BubbleLeftEdge
    LSR A
    LSR A
    LSR A
    TAY
    LDA BubbleRightEdgeBits,Y
    JMP BubbleMaskReady
BubbleLeftEdge:
    LDA $071C
    SEC
    SBC $A4,X
    TAY
    LDA $071A
    SBC $88,X
    BNE BubbleFarLeft
    TYA
    CMP #$18
    BCS BubbleFarLeft
    LSR A
    LSR A
    LSR A
    TAY
    LDA BubbleLeftEdgeBits,Y
    BNE BubbleMaskReady
BubbleFarLeft:
    LDA #$0F
    BNE BubbleMaskReady
BubbleRightEdgeBits:
    .db $07,$03,$01,$00,$00,$00,$00
BubbleLeftEdgeBits:
    .db $08,$0C,$0E
.endif
.endif

.if BATCH_BUBBLE_BANK
; Only this loop's geometry uses bank 2. The native movement, graphics and
; OAM allocator are in the other PRG windows and stay mapped for every slot.
.if !FAST_BUBBLE_EDGES
.org $CC90
.endif
BubblePass:
    LDX #$02
.if FAST_BUBBLE_PASS
    ; The emitter's vertical page and the camera are invariant for all
    ; three records. Resolve both before touching the first slot.
.if RESIDENT_PAIRB_BUBBLES
    LDA #$00
    STA $628D
    LDY $EE
    LDA $00A7,Y
BubblePassCheckPage:
    CMP #$01
    BNE BubblePassNative
.else
    LDY $EE
    LDA $00A7,Y
    CMP #$01
    BNE BubblePassNative
.endif
    LDA $071A
    CMP #$FF
    BNE BubblePassNext
    LDA $071C
    BMI BubblePassNative
.endif
BubblePassNext:
    STX $0B
.if FAST_IDLE_BUBBLES
    ; With a running timer the native move leaves a dormant slot intact.
    ; Its mask, OAM reservation and draw still go through the same path.
    LDA $DC,X
    CMP #$F8
.if FUSE_ACTIVE_BUBBLES
    BNE BubbleMoveActive
.else
    BNE BubbleMove
.endif
    LDA $078C
    BNE BubbleMoved
BubbleMove:
.endif
.if RESIDENT_PAIRB_BUBBLES
    JSR BubbleSpawnDispatch
.else
    JSR $B631
.endif
BubbleMoved:
.if THREAD_BUBBLE_PASS
    JMP BubbleGeometry
.else
    JSR BubbleGeometry
.endif
BubbleDrawSlot:
.if FAST_BUBBLE_PASS
.if INLINE_BUBBLE_SPRITE
    AND #$08
    BNE BubbleHiddenSlot
    JSR $83A4
    LDA $03B0
    STA $0203,Y
    LDA $03BB
    STA $0200,Y
    LDA #$74
    STA $0201,Y
    LDA #$02
    STA $0202,Y
.else
    LDY #$00
.if FAST_IDLE_BUBBLES
.if !THREAD_BUBBLE_PASS
    LDA $03D4
.endif
    AND #$08
    BNE BubbleDrawn
    JSR $EFD1
.else
    JSR $EFCA
.endif
.endif
.else
    JSR $EFC1
.endif
BubbleDrawn:
    DEX
    BPL BubblePassNext
    RTS
.if INLINE_BUBBLE_SPRITE
BubbleHiddenSlot:
    LDY #$00
    JMP BubbleDrawn
.endif
.if FAST_BUBBLE_PASS
BubblePassNative:
    STX $0B
.if RESIDENT_PAIRB_BUBBLES
    JSR BubbleSpawnDispatch
.else
    JSR $B631
.endif
    JSR $F38E
    JSR $F3D3
    JSR $EFC1
    DEX
    BPL BubblePassNative
    RTS
.if RESIDENT_PAIRB_BUBBLES
BubbleSpawnDispatch:
    BIT $628D
    BMI BubbleSpawnJumpB
    JMP $B631
BubbleSpawnJumpB:
    JMP BubbleSpawnB
.endif
.endif
.endif

.if FUSE_ACTIVE_BUBBLES
; The active-slot branch has already excluded the dormant sentinel.
; Follow the native $B681 arithmetic, then use its Y directly for clipping.
BubbleMoveActive:
    LDA $07A8,X
    AND #$01
    STA $07
    TAY
    LDA $0430,X
    SEC
    SBC $B69A,Y
    STA $0430,X
    LDA $DC,X
    SBC #$00
    CMP #$20
    BCS BubbleNewYReady
    LDA #$F8
BubbleNewYReady:
    STA $DC,X
    TAY
    LDA $C0,X
    CMP #$01
    BNE BubbleActivePageFallback
    JMP BubbleVerticalWithY
BubbleActivePageFallback:
    JMP BubbleGeometryNative
.endif
