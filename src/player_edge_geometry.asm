; Bank 1. Both rendering and terrain use the same player clipping rules.
.if FUSED_PLAYER_CLIP
.org $C4DF
PlayerEdgeNative:
    JSR $F3EF
    JMP $F388
PlayerBottomMasks:
    .db $F0,$70,$30,$10
PlayerClipNativeEnd:
.org $CA60
PlayerClipAbovePage:
    ; Page zero meets the native top edge at $0100.
    EOR #$FF
    CMP #$1F
    BCS PlayerTopFull
    ADC #$01
    LSR A
    LSR A
    LSR A
    TAY
    LDA PlayerTopMasks,Y
    JMP PlayerClipStore
PlayerTopFull:
    JMP PlayerClipVerticalFull
PlayerTopMasks:
    .db $00,$80,$C0,$E0
PlayerLeftMasks:
    .db $08,$0C,$0E
PlayerRightMasks:
    .db $07,$03,$01
PlayerClipTopEnd:
.endif
.org $CD80
PlayerEdgeGeometry:
.if FUSED_PLAYER_CLIP
    JMP PlayerClipHorizontal
PlayerClipVertical:
    STA $00
    LDA $C3,X
    STA $03B8
    LDY $A7,X
    BNE PlayerClipInside
    JMP PlayerClipAbovePage
PlayerClipInside:
    DEY
    BNE PlayerClipVerticalFull
    EOR #$FF
    CMP #$20
    BCS PlayerClipVerticalClear
    LSR A
    LSR A
    LSR A
    TAY
    LDA PlayerBottomMasks,Y
    BNE PlayerClipStore
PlayerClipVerticalFull:
    LDA #$F0
    BNE PlayerClipStore
PlayerClipVerticalClear:
    LDA #$00
PlayerClipStore:
    ORA $00
    STA $03D0,X
    LDY #$00
    LDX $0B
    RTS
PlayerClipVerticalEnd:
.else
    LDA $A7,X
    CMP #$01
    BNE PlayerEdgeNative
    STX $01
    JSR $F456
    LSR A
    LSR A
    LSR A
    LSR A
    STA $00
    LDA $C3,X
    STA $03B8
    EOR #$FF
    STA $07
    CMP #$20
    BCS PlayerEdgeHorizontalReady
    LSR A
    LSR A
    LSR A
    TAY
    LDA PlayerBottomMasks,Y
    ORA $00
    BNE PlayerEdgeStoreMask
PlayerEdgeHorizontalReady:
    LDA $00
PlayerEdgeStoreMask:
    STA $03D0,X
    LDA $8B,X
    SEC
    SBC $071C
    STA $03AD
    LDY #$00
    LDX $0B
    RTS
PlayerEdgeNative:
    JSR $F3EF
    JMP $F388
PlayerBottomMasks:
    .db $F0,$70,$30,$10
.endif

.if FUSED_PLAYER_CLIP
.org $D800
PlayerClipHorizontal:
    LDA $A7,X
    CMP #$03
    BCC PlayerClipNearPage
    JMP PlayerEdgeNative
PlayerClipNearPage:
    LDA $8B,X
    SEC
    SBC $071C
    STA $03AD
    TAY
    LDA $6F,X
    SBC $071A
    BEQ PlayerClipCurrentPage
    CMP #$FF
    BNE PlayerClipHorizontalFull
    TYA
    EOR #$FF
    CMP #$17
    BCS PlayerClipHorizontalFull
    ADC #$01
    LSR A
    LSR A
    LSR A
    TAY
    LDA PlayerLeftMasks,Y
    BNE PlayerClipHorizontalDone
PlayerClipCurrentPage:
    CPY #$00
    BNE PlayerClipRightEdge
    LDA #$08
    BNE PlayerClipHorizontalDone
PlayerClipRightEdge:
    CPY #$E8
    BCC PlayerClipHorizontalClear
    TYA
    EOR #$FF
    LSR A
    LSR A
    LSR A
    TAY
    LDA PlayerRightMasks,Y
    BNE PlayerClipHorizontalDone
PlayerClipHorizontalClear:
    LDA #$00
    BEQ PlayerClipHorizontalDone
PlayerClipHorizontalFull:
    LDA #$0F
PlayerClipHorizontalDone:
    JMP PlayerClipVertical
PlayerClipHorizontalEnd:
.endif
