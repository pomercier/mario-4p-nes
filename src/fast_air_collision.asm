; Bank 1, temporarily mapped at $C000 by the fixed-bank wrapper.
; C=0: native DE23 result for empty terrain or plain $54/$12/$13 floor completed.
; C=1: run native DE23, including every coin/block/special terrain case.
; X/EE are the active player. Fallback changes only A,Y,flags and $00..$07.
.org $CA80
TryAirCollision:
.if PLAIN_CASTLE_FLOOR
    LDA $A7,X
    CMP #$01
    BNE AirRejected
TryAirPageOne:
.endif
    LDA $0716
    BNE AirRejected
    LDA $0C,X
    CMP #$08
    BNE AirRejected
.if !PLAIN_CASTLE_FLOOR
    LDA $A7,X
    CMP #$01
    BNE AirRejected
.endif
    LDA $C3,X
    CMP #$20
    BCC AirRejected
    CMP #$CF
.if PLAIN_CASTLE_FLOOR
    BCC AirRectangle
.else
    BCS AirRejected
    JMP AirRectangle
.endif
AirRejected:
    SEC
    RTS

AirRectangle:
    ; Resolve the two envelope columns once, then visit rows together.
.if FAST_TERRAIN_ENVELOPE
    LDA $8B,X
    CLC
    ADC #$02
    STA $01
    TAY
    LDA $6F,X
    ADC #$00
    LSR A
    LDA ColumnNibble,Y
    BCC AirWriteLeft
    ORA #$D0
AirWriteLeft:
.else
    LDA #$02
    JSR AirColumn
.endif
    STA $06
    ; The second edge is eleven pixels to the right. Derive its column
    ; from the first one, including both circular-buffer page crossings.
    LDA $01
    AND #$0F
    CMP #$05
    LDA $06
.if PLAIN_CASTLE_FLOOR
    BCC AirStoreRight
.endif
    ADC #$00
    CMP #$10
    BNE AirNotOddPage
    LDA #$D0
    BNE AirStoreRight
AirNotOddPage:
    CMP #$E0
    BNE AirStoreRight
    LDA #$00
AirStoreRight:
    STA $00
    LDA #$05
    STA $01
    STA $07
    LDA $C3,X
    CLC
    ADC #$02
    AND #$F0
    SEC
    SBC #$20
    TAY
    LDA $C3,X
    AND #$F0
    STA $03
.if FAST_TERRAIN_ENVELOPE
    ; The guarded Y range makes the head row one or two rows above
    ; the feet. A bounded pass needs neither the generic loop nor its
    ; first and final row comparisons.
    LDA ($06),Y
    ORA ($00),Y
    BNE AirLocalRejected
    TYA
    CLC
    ADC #$10
    TAY
    CPY $03
    BEQ AirFeet
    LDA ($06),Y
    ORA ($00),Y
    BNE AirLocalRejected
    TYA
    ADC #$10
    TAY
.else
AirRows:
    CPY $03
    BEQ AirFeet
    LDA ($06),Y
    ORA ($00),Y
    BNE AirLocalRejected
    TYA
    CLC
    ADC #$10
    TAY
    JMP AirRows
.endif
AirFeet:
    LDA ($06),Y
    STA $04
    LDA ($00),Y
    STA $05
    ORA $04
    STA $02
.if FAST_TERRAIN_ENVELOPE
    ; Both bytes being zero proves the empty result. Other tiles still
    ; pass through the exact native foot-selection and tile rules.
    BEQ AirEmptyAccepted
.endif
    LDA $04
    CMP $05
.if SAME_TERRAIN_FOOT
    BEQ AirSameFoot
.else
    BEQ AirCheckFeet
.endif
    ; The native feet are X+3 and X+12, inside the X+2..13 envelope.
    ; At these two alignment boundaries both feet share one column.
    LDA $8B,X
    AND #$0F
    CMP #$03
    BEQ AirFeetLeftOnly
    CMP #$0D
    BNE AirCheckFeet
    LDA $05
    STA $04
    JMP AirCheckFeet
AirFeetLeftOnly:
    LDA $04
    STA $05
AirCheckFeet:
    LDA $04
    JSR AirPlainTile
    BCS AirLocalRejected
    LDA $05
    CMP $04
    BEQ AirBothValid
    LDA $05
    JSR AirPlainTile
    BCS AirLocalRejected
AirBothValid:
    LDA $04
    ORA $05
    BEQ AirEmptyCandidate
.if SAME_TERRAIN_FOOT
AirGroundReady:
.endif
    LDA $56,X
    BMI AirLocalRejected
    LDA $070D,X
    BNE AirLocalRejected
    LDA $C3,X
    AND #$0F
    CMP #$05
    BCS AirLocalRejected
.if PLAIN_CASTLE_FLOOR
    ; If the old envelope would have delegated, return the native A/P
    ; outputs as well as the identical persistent collision writes.
    LDA $04
    CMP #$62
    BEQ AirNativeFloor
    LDA $05
    CMP #$62
    BEQ AirNativeFloor
.endif
    LDA #$01
    BNE AirSetMode
.if PLAIN_CASTLE_FLOOR
AirNativeFloor:
    LDA #$81
    BNE AirSetMode
.endif
AirLocalRejected:
.if SAME_TERRAIN_FOOT
    SEC
    RTS
AirSameFoot:
    ; The empty pair took AirEmptyAccepted before reaching the equality
    ; check. Reload N/Z from the tile because CMP left Z set.
    TAY
    JSR AirPlainTile
    BCS AirLocalRejected
    BCC AirGroundReady
.else
    JMP AirRejected
.endif
AirEmptyCandidate:
    LDA $02
    BNE AirLocalRejected
AirEmptyAccepted:
    LDA #$00
AirSetMode:
    STA $00
    JMP AirAccepted

; Only empty cells, ordinary ground and the inert $12/$13 pipe surfaces.
; Pipe-entry tiles $10/$11 and all interactive tiles retain native handling.
; The castle floor $62 is solid in the native group-1 tile range.
AirPlainTile:
    BEQ AirPlainOK
    CMP #$54
    BEQ AirPlainOK
.if PLAIN_CASTLE_FLOOR
    CMP #$62
    BEQ AirPlainOK
.endif
    AND #$FE
    CMP #$12
    BEQ AirPlainOK
    SEC
    RTS
AirPlainOK:
    CLC
    RTS

AirAccepted:
    ; Exact persistent writes of DE23 for these conservative terrain cases.
    LDA #$FF
    STA $047E,X
    LDA $00
    BNE AirFloorAccepted
    LDA $014F,X
    BEQ AirStateNormal
    LDA #$01
    BNE AirStoreState
AirStateNormal:
    LDA $24,X
    BEQ AirFalling
    CMP #$03
    BNE AirStateReady
AirFalling:
    LDA #$02
AirStoreState:
    STA $24,X
AirStateReady:
    JMP AirSelectProbe
AirFloorAccepted:
    ; Plain floor, no head/side tiles and feet aligned within 4 pixels.
    LDA $C3,X
    AND #$F0
    STA $C3,X
    LDA #$00
    STA $56,X
    STA $0439,X
    STA $047C,X
    STA $24,X
    STA $039C
AirSelectProbe:
    LDY #$02
    LDA $045B,X
    BNE AirProbeBase
    LDA $E5,X
    BEQ AirProbeBase
    DEY
    LDA $014F,X
    BNE AirProbeBase
    DEY
AirProbeBase:
    LDA $E611,Y
    CLC
    ADC #$05
    STA $EB
    TAY
    INY
.if PLAIN_CASTLE_FLOOR
    BIT $00
    BMI AirNativeFloorResult
.endif
    LDA #$00
    CLC
    RTS
.if PLAIN_CASTLE_FLOOR
AirNativeFloorResult:
    ; The entry bank was called at $F780 and geometry tail-called here.
    ; Discard that return so the exact finish returns to the native caller.
    PLA
    PLA
    ; The last right-side sample was empty at snapped Y+24. Its row
    ; subtraction leaves C/V, and the final native DEC sets Z.
    LDA $C3,X
    CLC
    ADC #$10
    SEC
    SBC #$20
    PHP
    LDA #>(ExactTerrainReturn-1)
    PHA
    LDA #<(ExactTerrainReturn-1)
    PHA
    JMP RestoreNativeBank
.endif

; Resolve a native column pointer from the X offset in A, retaining X.
.if !FAST_TERRAIN_ENVELOPE
AirColumn:
    CLC
    ADC $8B,X
    STA $01
    LDA $6F,X
    ADC #$00
    LSR A
    BCC AirEvenColumn
    LDA $01
    LSR A
    LSR A
    LSR A
    LSR A
    ORA #$D0
    RTS
AirEvenColumn:
    LDA $01
    LSR A
    LSR A
    LSR A
    LSR A
    RTS
.endif
