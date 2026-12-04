; Bank 1 is mapped for every F0D9 call, including the title demo.
; Combine offscreen bits and relative coordinates for fully visible players.
; Native fallback retains every edge and unusual vertical-page case.
.org $DA00
PlayerDrawGeometry:
    LDX $EE
    LDA $A7,X
    CMP #$01
    BNE PlayerDrawNative
    LDA $C3,X
    CMP #$E0
    BCS PlayerDrawNative
    STA $03B8
    LDA $8B,X
    SEC
    SBC $071C
    STA $03AD
    LDA $6F,X
    SBC $071A
    BNE PlayerDrawNative
    LDA $03AD
    SEC
    SBC #$01
    CMP #$E7
    BCS PlayerDrawNative
    LDA #$00
    STA $03D0,X
    LDX $0B
    RTS
PlayerDrawNative:
.if FAST_PLAYER_EDGES
    JMP $CD80
.else
    JSR $F3EF
    JMP $F388
.endif

; Physics already maps bank 1 for the terrain worker. Reuse the relative X
; that proves the zero clipping mask, instead of subtracting the camera again.
.org $DA39
PlayerGeometryAndTerrain:
    LDX $EE
    LDA $A7,X
    CMP #$01
    BNE PlayerPhysicsEdge
    LDA $C3,X
    CMP #$E0
    BCS PlayerPhysicsEdge
    STA $03B8
    LDA $8B,X
    SEC
    SBC $071C
    STA $03AD
    LDA $6F,X
    SBC $071A
    BNE PlayerPhysicsEdge
    LDA $03AD
    BEQ PlayerPhysicsEdge
    CMP #$E8
    BCS PlayerPhysicsEdge
    LDA #$00
    STA $03D0,X
    STX $04
    LDY #$00
    JSR $E51A
.if PLAIN_CASTLE_FLOOR
    JMP TryAirPageOne
.else
    JMP $CA80
.endif
PlayerPhysicsEdge:
.if FAST_PLAYER_EDGES
    JSR $CD80
    LDX $EE
    JSR $E51A
.else
    JSR $F3EF
    JSR $8470
.endif
    JMP $CA80

