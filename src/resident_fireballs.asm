; Bank 2. Four slots in structure-of-arrays order, owned by Toad and Peach.
; Native world-hit and OAM routines remain shared with the first pair.
.org $D300
ShotState = $6000
ShotVX = $6004
ShotVY = $6008
ShotXPage = $600C
ShotX = $6010
ShotYPage = $6014
ShotY = $6018
ShotXFraction = $601C
ShotYFraction = $6020
ShotVYFraction = $6024
ShotBounce = $6028
ShotBox = $602C

RunResidentFireballs:
    LDA ShotState
    ORA ShotState+1
    ORA ShotState+2
    ORA ShotState+3
    BNE RunResidentOwners
    LDA $0A
    BEQ RunResidentOwners
    LDA $E0
    AND #$40
    BEQ ResidentCheckSecondInput
    AND PreviousShotActions
    BEQ RunResidentOwners
ResidentCheckSecondInput:
    LDA $E1
    AND #$40
    BEQ ResidentPassDone
    AND PreviousShotActions+1
    BNE ResidentPassDone
RunResidentOwners:
    LDX #$01
    JSR RunResidentFireballOwner
    LDX #$00
    JSR RunResidentFireballOwner
ResidentPassDone:
    CLC
    RTS

RunResidentFireballOwner:
    LDA $075A,X
    BMI ResidentOwnerDone
    STX $EE
    LDA $E5,X
    CMP #$02
    BCC ResidentOwnerWater
    LDA $E0,X
    AND #$40
    BEQ ResidentUpdateSlots
    AND PreviousShotActions,X
    BNE ResidentUpdateSlots
    LDA ShotOwnerCursor,X
    AND #$01
    CPX #$00
    BEQ ResidentCheckSpawnSlot
    ORA #$02
ResidentCheckSpawnSlot:
    TAY
    LDA ShotState,Y
    BNE ResidentUpdateSlots
    STY $0E
    LDA $A7,X
    CMP #$01
    BNE ResidentUpdateSlots
    LDA $045B,X
    BNE ResidentUpdateSlots
    LDA $24,X
    CMP #$03
    BEQ ResidentUpdateSlots
    LDA #$20
    STA $FF
    LDA #$02
    STA ShotState,Y
    LDA $06C7,X
    STA $0711,X
    SEC
    SBC #$01
    STA $0772,X
    INC ShotOwnerCursor,X
ResidentUpdateSlots:
    TXA
    ASL A
    TAX
    JSR StepResidentFireball
    INX
    JSR StepResidentFireball
ResidentOwnerWater:
    LDA $0A
    BEQ ResidentOwnerBubbles
ResidentOwnerDone:
    RTS
ResidentOwnerBubbles:
    JMP BubblePassEntry

StepResidentFireball:
    STX $0B
    LDA ShotState,X
    BMI ResidentExplosion
    BNE ResidentInitializeFlight
    RTS
ResidentExplosion:
    LDA ShotY,X
    STA $03BA
    LDA ShotX,X
    SEC
    SBC $071C
    STA $03AF
    LDA $2C,X
    PHA
    LDA ShotState,X
    STA $2C,X
    JSR $EED1
    LDA $2C,X
    STA ShotState,X
    PLA
    STA $2C,X
    RTS
ResidentInitializeFlight:
    CMP #$01
    BEQ ResidentFlight
    LDY $EE
    LDA $008B,Y
    CLC
    ADC #$04
    STA ShotX,X
    LDA $006F,Y
    ADC #$00
    STA ShotXPage,X
    LDA $00C3,Y
    STA ShotY,X
    LDA #$01
    STA ShotYPage,X
    STX $0E
    LDX $EE
    LDY $013A,X
    DEY
    BPL ResidentDirectionReady
    LDY #$03
ResidentDirectionReady:
    LDX $0E
    LDA $B58E,Y
    STA ShotVX,X
    LDA #$04
    STA ShotVY,X
    LDA #$07
    STA ShotBox,X
    DEC ShotState,X
ResidentFlight:
    ; Fixed downward acceleration, including native signed clamps and
    ; the pre-acceleration fractional carry into the vertical position.
    LDA #$50
    STA $00
    LDA #$03
    STA $02
    LDA ShotYFraction,X
    CLC
    ADC ShotVYFraction,X
    STA ShotYFraction,X
    LDY #$00
    LDA ShotVY,X
    BPL ResidentVerticalVelocity
    DEY
ResidentVerticalVelocity:
    STY $07
    ADC ShotY,X
    STA ShotY,X
    TYA
    ADC ShotYPage,X
    STA ShotYPage,X
    LDA ShotVYFraction,X
    CLC
    ADC #$50
    STA ShotVYFraction,X
    LDA ShotVY,X
    ADC #$00
    STA ShotVY,X
    CMP #$03
    BMI ResidentHorizontal
    LDA ShotVYFraction,X
    BPL ResidentHorizontal
    LDA #$03
    STA ShotVY,X
    LDA #$00
    STA ShotVYFraction,X
ResidentHorizontal:
    LDA ShotVX,X
    CMP #$40
    BEQ ResidentRight
    CMP #$C0
    BEQ ResidentLeft
    JSR ResidentFractionalX
    JMP ResidentPositionReady
ResidentRight:
    LDA ShotX,X
    CLC
    ADC #$04
    STA ShotX,X
    BCC ResidentPositionReady
    INC ShotXPage,X
    JMP ResidentPositionReady
ResidentLeft:
    LDA ShotX,X
    SEC
    SBC #$04
    STA ShotX,X
    BCS ResidentPositionReady
    DEC ShotXPage,X
ResidentPositionReady:
    JSR ResidentFireballGeometry
    JSR ResidentFireballBackground
    LDA $03D3
    AND #$CC
    BNE ResidentClearFlight
    ; Collisions keep their original frame parity, occupied slots and
    ; order. The native hit routine reads and changes only the shot state.
    LDA $09
    LSR A
    BCS ResidentDrawFlight
    LDA $0F
    ORA $10
    ORA $11
    ORA $12
    ORA $13
    BEQ ResidentDrawFlight
.if RESIDENT_COLLISION_LOOP
    JSR ResidentFireballEnemyLoop
.else
    LDA ShotState,X
    BMI ResidentDrawFlight
    LDA $2C,X
    PHA
    LDA ShotState,X
    STA $2C,X
    JSR ResidentEnemyHitEntry
    LDA $2C,X
    STA ShotState,X
    PLA
    STA $2C,X
.endif
ResidentDrawFlight:
    JMP $B607
ResidentClearFlight:
    LDA #$00
    STA ShotState,X
    RTS

ResidentFractionalX:
    ASL A
    ASL A
    ASL A
    ASL A
    STA $01
    LDA ShotVX,X
    LSR A
    LSR A
    LSR A
    LSR A
    CMP #$08
    BCC ResidentIntegerX
    ORA #$F0
ResidentIntegerX:
    STA $00
    LDY #$00
    CMP #$00
    BPL ResidentXFallingCarry
    DEY
ResidentXFallingCarry:
    STY $02
    LDA ShotXFraction,X
    CLC
    ADC $01
    STA ShotXFraction,X
    LDA ShotX,X
    ADC $00
    STA ShotX,X
    LDA ShotXPage,X
    ADC $02
    STA ShotXPage,X
    RTS
