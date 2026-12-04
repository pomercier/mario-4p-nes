; Bank 2. Prepare an enemy's relative position and both clipping axes in
; one pass. Page-one vertical masks share the immutable bubble table.
.org $D700
EnemyGeometry:
.if RELATIVE_ENEMY_CLIP
    INX
    INX
    LDA $A7,X
    CMP #$01
    BNE EnemyGeometryNative
    LDA $8B,X
    SEC
    SBC $071C
    STA $03AE
    ; The native return exposes the low-byte subtraction's carry and overflow.
    PHP
    LDA $6F,X
    SBC $071A
    BNE EnemyClipOtherPage
    LDA $03AE
    BEQ EnemyClipLeftmost
    CMP #$E8
    BCS EnemyClipRight
    LDY $C3,X
    CPY #$E0
    BCS EnemyClipBelow
    STY $03B9
    LDA #$00
    STA $00
    STA $03D2
    BEQ EnemyClipReady

EnemyClipOtherPage:
    ; AE7D always makes the right boundary left + 255. The left boundary
    ; can affect the previous page only when its relative low byte is nonzero.
    CMP #$FF
    BNE EnemyClipFar
    LDA $03AE
    BEQ EnemyClipFar
    EOR #$FF
    TAY
    LDA $D901,Y
    JMP EnemyClipVertical
EnemyClipRight:
    EOR #$FF
    TAY
    LDA $D800,Y
    JMP EnemyClipVertical
EnemyClipLeftmost:
    LDA $D900
    BNE EnemyClipVertical
EnemyClipBelow:
    LDA #$00
    BEQ EnemyClipVertical
EnemyClipFar:
    LDA #$0F
EnemyClipVertical:
    STA $00
    LDY $C3,X
    STY $03B9
    LDA $DF00,Y
    ORA $00
    STA $03D2
    TYA
    EOR #$FF
    STA $07
EnemyClipReady:
    STX $04
    LDA #$02
    STA $01
    LDA $03AE
    PLP
    LDY #$01
    LDX #$06
    RTS
.else
    INX
    INX
    LDA $A7,X
    CMP #$01
    BNE EnemyGeometryNative
    LDA $C3,X
    STA $03B9
    CMP #$E0
    BCS EnemyGeometryEdges
    LDA $8B,X
    SEC
    SBC $071C
    STA $03AE
    TAY
    LDA $6F,X
    SBC $071A
    BNE EnemyGeometryEdges
    TYA
    BEQ EnemyGeometryEdges
    CMP #$E8
    BCS EnemyGeometryEdges
    LDA #$00
    STA $00
    STA $03D2
    BEQ EnemyGeometryReady

EnemyGeometryNative:
    LDA #$02
    JSR $F914
    INX
    INX
    LDY #$01
    JSR $F3BB
    LDX #$06
    RTS

EnemyGeometryEdges:
    ; The two native horizontal probes interpret the high subtraction
    ; as signed. This retains its behavior even when the camera wraps.
    LDA $071D
    SEC
    SBC $8B,X
    TAY
    LDA $071B
    SBC $6F,X
    BMI EnemyGeometryFar
    BNE EnemyGeometryLeft
    LDA $D800,Y
    BNE EnemyGeometryVertical
EnemyGeometryLeft:
    LDA $071C
    SEC
    SBC $8B,X
    TAY
    LDA $071A
    SBC $6F,X
    BMI EnemyGeometryNoHorizontal
    BNE EnemyGeometryFar
    LDA $D900,Y
    BNE EnemyGeometryVertical
EnemyGeometryNoHorizontal:
    LDA #$00
    BEQ EnemyGeometryVertical
EnemyGeometryFar:
    LDA #$0F
EnemyGeometryVertical:
    STA $00
    LDY $C3,X
    LDA $DF00,Y
    ORA $00
    STA $03D2
    TYA
    EOR #$FF
    STA $07
EnemyGeometryReady:
    STX $04
    LDA #$02
    STA $01
    LDA $8B,X
    SEC
    SBC $071C
    STA $03AE
    LDY #$01
    ; The fixed-bank caller restores the mapper with X and reloads
    ; the original object cursor. That also restores the native N/Z.
    LDX #$06
    RTS

.endif

.if RELATIVE_ENEMY_CLIP
EnemyGeometryNative:
    LDA #$02
    JSR $F914
    INX
    INX
    LDY #$01
    JSR $F3BB
    LDX #$06
    RTS
.endif
