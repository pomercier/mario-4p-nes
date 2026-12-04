; Banked fallbacks that use the native pair's physical player fields.
PairPlayerState = $0C
AreaType = $0A
PairPlayerYPage = $A7
PairPlayerY = $C3
PairPlayerFloat = $24
PairPlayerPad = $E0
PairPlayerForm = $E5
PairPlayerFacing = $013A
PairPlayerDx = $3D
PairPlayerDirection = $1C
PairFrozen = $DF
PairBothAlive = $0461
PairActionsPending = $0462
PairPlayerLives = $075A
PairFrame = $09
PairObjectIndex = $0B

.pad $ACBF,$FF
PrepareActorPair:
    LDA #$00
    STA PairBothAlive
    LDA PairPlayerLives
    ORA PairPlayerLives+1
    BMI @pending
    INC PairBothAlive
@pending:
    LDA #$02
    STA PairActionsPending
.if $ != $ACD4
    .error "Pair preparation exceeds its mapper span"
.endif

.pad $ACE5,$FF
AnimatePairProjectiles:
    LDA PairFrame
    LSR A
    LSR A
    TAX
    AND #$01
    EOR #$64
    STA $0153
    TXA
    AND #$02
    BEQ @palette
    LDA #$C0
@palette:
    ORA #$02
    STA $0154
.if $ != $ACFD
    .error "Pair projectile animation exceeds its mapper span"
.endif

.pad $AD07,$FF
RunPairEnemySlots:
    LDX #$00
RunPairEnemySlot:
    STX PairObjectIndex
    ; The central enemy worker occupies the next three bytes.
.if $ != $AD0B
    .error "Pair enemy slot setup exceeds its mapper span"
.endif

.pad $AD0E,$FF
FinishPairEnemySlot:
    LDA $0110,X
    BEQ @next
    JSR $831E
@next:
    INX
    CPX #$06
    BNE RunPairEnemySlot
.if $ != $AD1B
    .error "Pair enemy slot loop exceeds its mapper span"
.endif

.pad $AD1E,$FF
FinishPairFrame:
    JSR $BF04
    LDX #$01
    JSR $BEA6
    DEX
    JSR $BEA6
    JSR $BB67
    LDA AreaType
    BNE @land
    JSR $B72C
    JMP @shared
@land:
    JSR $B987
@shared:
    JSR $B6A9
    LDA PairFrame
    AND #$07
    BNE @actors
    JSR $89F9
@actors:
    JSR $AD70
    JSR $ADAF
.if $ != $AD4C
    .error "Pair frame tail exceeds its mapper span"
.endif

.pad $AD6C,$FF
    JMP $909C
    RTS
.if $ != $AD70
    .error "Column update adapter exceeds its mapper span"
.endif

.pad $AD70,$FF
    LDX #$01
    LDA PairPlayerYPage,X
    CMP #$02
    BPL $AD8B
    LDA $079A,X
    BEQ $AD9D
    CMP #$04
    BNE $AD8B
    LDA $0770
    BNE $AD8B
    STX ActiveActor
.if $ != $AD88
    .error "Pair palette timer entry exceeds its mapper span"
.endif

.pad $ADA2,$FF
LatchPairActorButtons:
    AND #$C0
    STA $0151,X
    LDA #$00
    STA PairPlayerPad,X
    DEX
    BPL $AD72
    RTS
.if $ != $ADAF
    .error "Pair input latch exceeds its mapper span"
.endif

.pad $ADAF,$FF
    LDA $071C
    STA $073F
    LDA $071A
.if $ != $ADB8
    .error "Pair camera write exceeds its mapper span"
.endif

.pad $ADB8,$FF
SavePairNametable:
    LSR A
    LDA $076D
    AND #$FE
    ADC #$00
    STA $076D
    RTS
.if $ != $ADC4
    .error "Pair nametable selection exceeds its mapper span"
.endif

.pad $ADC4,$FF
MergePairCarriedMotion:
    LDA PairBothAlive
    BEQ @unpaired
    LDA $039E
    BEQ $ADE4
    LDA $039F
    BEQ $ADE4
    BNE $ADDD
@unpaired:
    LDA $039E
    ORA $039F
    BEQ $ADE4
.if $ != $ADDD
    .error "Pair motion selection exceeds its mapper span"
.endif

.pad $AE37,$FF
    BCC @scroll
    INC $071A
@scroll:
    JSR $AE7D
.if $ != $AE3F
    .error "Pair page carry exceeds its mapper span"
.endif

.pad $AE92,$FF
    BMI $AEA3
    DEC PairActionsPending
    STX ActiveActor
.if $ != $AE99
    .error "Pair actor entry exceeds its mapper span"
.endif

.pad $AEBE,$FF
PreparePairEntrance:
    LDA #$00
    STA PairPlayerPad,X
    LDA $0752,X
    CMP #$02
    BEQ @side_pipe
    LDA #$00
    LDY PairPlayerY,X
    CPY #$30
    BCC $AF4F
    LDA $06F8
    CMP #$06
    BEQ @vertical_pipe
    CMP #$07
    BNE @resume
@vertical_pipe:
    LDA $03C3,X
    CMP #$03
    BCS @wait_entrance
    LDA #$01
    JMP $AF4F
@wait_entrance:
    JSR $B0EF
    LDA PairActionsPending
    BEQ @done
    DEC $06DB
    BNE @done
    INC $0763
    JMP $B1EB
@side_pipe:
    LDA $0758
    BNE @vine
    DEC PairPlayerY,X
    LDA PairPlayerY,X
    CMP #$91
    BCC @resume
    RTS
@vine:
    LDA $0399
    CMP #$60
    BNE @done
    LDA PairPlayerY,X
    CMP #$99
    LDY #$00
    LDA #$01
    BCC @choose_pose
    LDA #$03
    STA PairPlayerFloat,X
    INY
    LDA #$08
    STA $05B4
@choose_pose:
    STY $0716
    JSR $AF4F
    LDA $8B,X
    CMP #$48
    BCC @done
@resume:
    LDA #$08
    STA PairPlayerState,X
    LDA #$01
    STA PairPlayerFacing,X
    LSR A
    STA $0716
    LDA PairBothAlive
    BEQ @clear_entrances
    TXA
    BNE @done
@clear_entrances:
    STA $0758
    STA $0752
    STA $0753
@done:
    RTS
.if $ != $AF4F
    .error "Pair entrance adapter exceeds its mapper span"
.endif

.pad $AF51,$FF
FilterPairPlayerInput:
    LDA PairPlayerState,X
    CMP #$0B
    BEQ @freeze
    LDA AreaType
    BNE @crouch
    LDY PairPlayerYPage,X
    DEY
    BNE @clear
    LDA PairPlayerY,X
    CMP #$D0
    BCC @crouch
@clear:
    LDA #$00
    STA PairPlayerPad,X
@crouch:
    LDA PairPlayerPad,X
    AND #$04
    BEQ @freeze
    LDA PairPlayerFloat,X
    BNE @freeze
    LDA PairPlayerPad,X
    AND #$03
    BEQ @freeze
    LDA #$00
    STA PairPlayerPad,X
@freeze:
    LDA $0461
    BEQ MovePairPlayer
    LDA PairPlayerState,X
    CMP #$09
    BCS MovePairPlayer
    LDA PairFrozen
    BEQ MovePairPlayer
    LDA #$00
    STA $076A
    RTS

.pad $AF98,$EA
MovePairPlayer:
    JSR $B1FF
    LDA #$01
    LDY PairPlayerForm,X
    BEQ @box
    LDA #$00
    LDY $045B,X
    BEQ @box
    LDA #$02
@box:
    STA $048A,X
    LDA #$01
    LDY PairPlayerDx,X
    BEQ @camera
    BPL @direction
    ASL A
@direction:
    STA PairPlayerDirection,X
@camera:
    JSR $ADC4
.if $ != $AFBB
    .error "Player movement adapter exceeds its mapper span"
.endif

.pad $AFC9,$FF
    LDX ActiveActor
.if $ != $AFCB
    .error "Pair collision tail exceeds its mapper span"
.endif

.pad $AFDF,$FF
PairActorAttributes = $03C3
PairRoomSelector = $0758
PairActorEntrance = $0752

    LDA PairActorAttributes,X
    AND #$DF
    STA PairActorAttributes,X
    LDA PairPlayerYPage,X
    CMP #$02
    BMI $B04B
    LDX #$01
    STX $0723
    LDY #$04
    STY $07
    DEX
.if $ != $AFF7
    .error "Pair pit entry exceeds its mapper span"
.endif

.pad $B002,$FF
PitObjectIndex = $0E
PitThreshold = $07
PitDeathStarted = $0713
PitDeadActor = $DAA7

SetPairPitState:
    STX PitObjectIndex
    LDX ActiveActor
    LDY PairPlayerState,X
    LDX PitObjectIndex
    CPY #$0B
    BEQ @threshold
    LDY PitDeathStarted
    BNE @death_threshold
    INY
    STY $FC
    STY PitDeathStarted
    LDX ActiveActor
    LDY #$0B
    STY PairPlayerState,X
    JSR PitDeadActor
    LDX PitObjectIndex
@death_threshold:
    LDY #$06
    STY PitThreshold
@threshold:
    CMP PitThreshold
    BMI $B04B
    DEX
    BMI $B04E
.if $ != $B02F
    .error "Pit state adapter exceeds its mapper span"
.endif

.pad $B02F,$FF
    LDY $07B1
    BNE @exit
    LDX ActiveActor
    LDA #$06
    STA PairPlayerState,X
    LDA $07F8
    ORA $07F9
    ORA $07FA
    BNE @exit
    LDA #$06
    STA PairPlayerState
    STA PairPlayerState+1
@exit:
    LDX ActiveActor
    RTS

PlacePitRoomEntrance:
    LDX ActiveActor
    LDA #$04
    STA PairPlayerYPage,X
    LDA #$00
    STA PairRoomSelector
    JSR SelectPairRoomExit
    LDA #$03
    STA PairActorEntrance,X
    RTS
.if $ != $B062
    .error "Pair pit exit exceeds its mapper span"
.endif

.pad $B062,$FF
AdvancePairRoomEntry:
    LDA PairPlayerYPage,X
    BNE @start
    LDA PairPlayerY,X
    CMP #$E4
    BCC SelectPairRoomExit
@start:
    LDA #$08
    STA PairRoomSelector
    LDY #$03
    STY PairPlayerFloat,X
    JMP $AF4F

SelectPairRoomExit:
    LDA PairBothAlive
    BEQ @regular_exit
    LDA #$08
    CMP PairPlayerState
    BNE @check_walk
    CMP PairPlayerState+1
    BEQ @wait_pair
@check_walk:
    LDA #$01
    CMP PairPlayerState
    BNE $B061
    CMP PairPlayerState+1
    BNE $B061
    LDA #$08
    STA PairRoomSelector
@regular_exit:
    LDY #$02
    BNE SetPairRoomExit
@wait_pair:
    LDA PairPlayerYPage
    AND PairPlayerYPage+1
    CMP #$04
    BCC $B061
    LDA #$00
    STA PairRoomSelector
    LDA #$03
    STA PairActorEntrance,X
    BNE SchedulePairRoomLoad

AdvancePairPipeDown:
    INC PairPlayerY,X
    JSR $ADC4
    LDY #$00
    LDA $06D3
    BNE AdvancePairPipeTimer
    INY
    LDA AreaType
    CMP #$03
    BNE AdvancePairPipeTimer
    INY
    BNE AdvancePairPipeTimer

AdvancePairPipeRight:
    JSR $B0EF
    LDA PairBothAlive
    BEQ @pick_exit
    LDA #$02
    CMP PairPlayerState
    BNE $B110
    CMP PairPlayerState+1
    BNE $B110
@pick_exit:
    LDY #$02
AdvancePairPipeTimer:
    DEC $06DB
    BNE FinishPairRoomTransition
SetPairRoomExit:
    STY PairActorEntrance
    STY PairActorEntrance+1
SchedulePairRoomLoad:
    LDA #$01
    STA $0769
    LSR A
    STA $E3
    STA $0722
FinishPairRoomTransition:
    RTS
.if $ != $B0EF
    .error "Pair room transitions exceed their mapper span"
.endif

.pad $B0FF,$FF
    JMP $AF4F

PairGrowthState:
    LDA PairFrozen
    CMP #$F8
    BCS PrimePairTransformTimer
    CMP #$C5
    BCS $B130
    JMP $B140
    NOP
    NOP

PairTransformationState:
    LDA #$00
    STA $045B,X
    LDA PairFrozen
    CMP #$F0
    BCS @prime
    CMP #$C8
    BEQ $B140
    JMP FilterPairPlayerInput
@prime:
    BNE $B130
PrimePairTransformTimer:
    LDA $070B,X
    BNE $B130
    STA $06C9,X
    INC $070B,X
    RTS
.if $ != $B131
    .error "Pair transformation adapter exceeds its mapper span"
.endif

.pad $B131,$FF
    LDA #$00
    STA PairPlayerPad
    STA PairPlayerPad+1
.if $ != $B137
    .error "Pair input reset exceeds its mapper span"
.endif

.pad $B137,$FF
    LDA PairFrozen
    CMP #$F0
    BCS $B170
    JMP FilterPairPlayerInput

ResumePairNormalMotion:
    LDA #$00
    STA PairFrozen
    LDA #$08
    STA PairPlayerState,X
    RTS

UpdatePairInjuryPalette:
    LDA PairFrozen
    CMP #$C0
    BEQ @reset
    LDA PairFrame
    LSR A
    LSR A
    AND #$03
    STA $00
    LDA PairActorAttributes,X
    AND #$FC
    ORA $00
    STA PairActorAttributes,X
    RTS
@reset:
    JSR ResumePairNormalMotion
UpdatePairNormalPalette:
    LDA PairActorAttributes,X
    AND #$FC
    ORA PairActorPaletteOffset,X
    STA PairActorAttributes,X
    RTS
PairActorPaletteOffset:
    .db 0, 1
.if $ != $B173
    .error "Pair palette state exceeds its mapper span"
.endif

.pad $B199,$FF
PairExitActorPalette:
    ; Set the existing sprite-priority bit and keep the actor palette.
    .db $20, $21

AdvancePairStageExit:
    LDA #$01
    JSR $AF4F
    LDA PairPlayerY,X
    CMP #$AE
    BCC @check_exit
    LDA $0723
    BEQ @check_exit
    LDA #$20
    STA $FC
    LDA #$00
    STA $0723
@check_exit:
    LDA $047E,X
    LSR A
    BCS @advance
    LDA $0746
    BNE @palette
    INC $0746
@palette:
    LDA PairExitActorPalette,X
    STA PairActorAttributes,X
@advance:
    LDA PairActionsPending
    BEQ ReturnFromPairStageExit
    LDA $0746
    CMP #$05
    BNE ReturnFromPairStageExit
    INC $075C
    LDA $075C
    CMP #$03
    BNE FinishPairStageExit
    LDY $E4
    LDA $0748
    CMP $B191,Y
    BCC FinishPairStageExit
    INC $075D
FinishPairStageExit:
    INC $0761
    JSR $99D7
    INC $0757
    JSR SchedulePairRoomLoad
    STA $074E
    LDA #$80
    STA $FC
ReturnFromPairStageExit:
    RTS
.if $ != $B1FF
    .error "Pair stage exit exceeds its mapper span"
.endif

.pad $B1FF,$FF
UpdatePairCrouchAndMotion:
    LDA #$00
    LDY PairPlayerForm,X
    BEQ @save_crouch
    LDA PairPlayerFloat,X
    BNE @motion
    LDA PairPlayerPad,X
    AND #$04
@save_crouch:
    STA $045B,X
@motion:
    JSR $B33A
    LDA $070B,X
    BNE $B22B
    LDY PairPlayerFloat,X
    CPY #$03
    BEQ $B223
    LDA #$18
    STA $077F,X
.if $ != $B223
    .error "Pair motion entry exceeds its mapper span"
.endif

.pad $B234,$FF
    JSR $B47C
.if $ != $B237
    .error "Pair movement continuation exceeds its mapper span"
.endif

.pad $B33A,$FF
CheckPairClimbMotion:
    LDA PairPlayerFloat,X
    CMP #$03
    BNE $B367
    LDY #$00
    LDA PairPlayerPad,X
    AND #$0C
    AND $047E,X
    BEQ @apply
    INY
    AND #$08
    BNE @apply
    INY
@apply:
    LDA $B337,Y
    STA $0439,X
    LDA $B334,Y
    STA $56,X
    BMI @slow
    LDA #$04
    .db $2C ; BIT skips the alternate immediate load.
@slow:
    LDA #$08
    STA $06C7,X
.if $ != $B366
    .error "Pair climb motion exceeds its mapper span"
.endif

.pad $B38A,$FF
    BMI $B407
    LDA #$20
    STA $0774,X
    LDY #$00
    TYA
.if $ != $B394
    .error "Pair jump initialization exceeds its mapper span"
.endif

.pad $B50F,$FF
PairFireCursor = $06F2
PairFireSlots = $2C
PairFireObject = $0E

CheckPairFire:
    LDA PairPlayerLives,X
    BMI $B50E
    STX ActiveActor
    LDA PairPlayerForm,X
    CMP #$02
    BCC $B570
    LDA PairPlayerPad,X
    AND #$40
    BEQ @advance
    AND $0151,X
    BNE @advance
    LDA PairFireCursor,X
    AND #$01
    TAX
    LDA ActiveActor
    BEQ @check_slot
    INX
    INX
@check_slot:
    LDA PairFireSlots,X
    BNE @advance
    STX PairFireObject
    LDX ActiveActor
    LDY PairPlayerYPage,X
    DEY
    BNE @advance
    LDA $045B,X
    BNE @advance
    LDA PairPlayerFloat,X
    CMP #$03
    BEQ @advance
    LDA #$20
    STA $FF
    LDX PairFireObject
    LDA #$02
    STA PairFireSlots,X
    LDX ActiveActor
    LDA $06C7,X
    STA $0711,X
    SEC
    SBC #$01
    STA $0772,X
    INC PairFireCursor,X
@advance:
    LDX #$00
    JSR $B592
    LDX #$01
    JSR $B592
.if $ != $B570
    .error "Pair fireball request exceeds its mapper span"
.endif

.pad $B587,$FF
    RTS
DrawBurstFireball:
    JSR $F395
    JMP $EED1
.if $ != $B58E
    .error "Pair fireball burst exceeds its mapper span"
.endif

.pad $B58E,$FF
PairFireDirectionSpeed:
    ; Native velocities for right and left, with the paired
    ; transitional direction values retained in slots 2 and 3.
    .db 64, -64, -122, -87
.if $ != $B592
    .error "Pair fireball direction table exceeds its mapper span"
.endif

.pad $B592,$FF
    LDA ActiveActor
    BEQ $B598
.if $ != $B596
    .error "Pair projectile owner exceeds its mapper span"
.endif

.pad $B596,$FF
InspectPairFireball:
    INX
    INX
    STX PairObjectIndex
    LDY PairFireSlots,X
    BMI DrawBurstFireball
.if $ != $B59E
    .error "Pair fireball state exceeds its mapper span"
.endif

.pad $B5A5,$FF
PairFireX = $93
PairFireXPage = $77
PairFireY = $CB
PairFireYPage = $AF
PairFireDx = $45
PairFireDy = $5E

PlacePairFireball:
    TAY
    LDA $008B,Y
    CLC
    ADC #$04
    STA PairFireX,X
    LDA $006F,Y
    ADC #$00
    STA PairFireXPage,X
    LDA $00C3,Y
    STA PairFireY,X
    LDA #$01
    STA PairFireYPage,X
    STX PairFireObject
    LDX ActiveActor
    LDY PairPlayerFacing,X
    DEY
    BPL @direction
    LDY #$03
@direction:
    LDX PairFireObject
    LDA $B58E,Y
    STA PairFireDx,X
    LDA #$04
    STA PairFireDy,X
    LDA #$07
    STA $0492,X
    DEC PairFireSlots,X
.if $ != $B5DC
    .error "Pair fireball placement exceeds its mapper span"
.endif

.pad $B5FD,$FF
CheckPairFireballEdge:
    LDA $03D3
    AND #$CC
    BNE ClearPairFireball
.if $ != $B604
    .error "Pair fireball edge check exceeds its mapper span"
.endif

.pad $B607,$FF
DrawPairFireball:
    JSR $83A4
    LDA $03BA
    STA $0200,Y
    LDA $03AF
    STA $0203,Y
    LDA $0153
    STA $0201,Y
    LDX ActiveActor
    LDA $0154
    EOR PairFireballPalette,X
    STA $0202,Y
    LDX PairObjectIndex
    RTS
PairFireballPalette:
    .db $00, $03
ClearPairFireball:
    LDA #$00
    STA PairFireSlots,X
    RTS
.if $ != $B631
    .error "Pair fireball rendering exceeds its mapper span"
.endif

.pad $B643,$FF
ChooseProjectileOrigin:
    LDY ActiveActor
    LDA $0461
    BEQ @origin
    LDA $07A7
    AND #$01
    TAY
    LDA PairPlayerState,Y
    CMP #$02
    BEQ $B699
@origin:
    LDA PairPlayerFacing,Y
    LSR A
    LDA #$00
    BCC @offset
    LDA #$07
@offset:
    ADC $008B,Y
    STA $A4,X
.if $ != $B666
    .error "Projectile origin adapter exceeds its mapper span"
.endif

.pad $B69E,$FF
CheckPairContactEffect:
    CMP #$02
    BNE FinishPairContactEffect
    LDA PairBothAlive
    BNE ActorContactEffect
    BEQ FinishPairContactEffect

UpdatePairContactEffects:
    LDA $E2
    BEQ $B699
    LDX #$01
NextPairContactEffect:
    LDA PairPlayerState,X
    CMP #$08
    BCC CheckPairContactEffect
    CMP #$0B
    BEQ FinishPairContactEffect
ActorContactEffect:
    LDA PairPlayerYPage,X
    CMP #$02
    BCS FinishPairContactEffect
    LDA $077E
    BNE FinishPairContactEffect
    LDA $07F8
    ORA $07F9
    ORA $07FA
    BEQ ResetPairContactForm
    LDY $07F8
    DEY
    BNE @advance
    LDA $07F9
    ORA $07FA
    BNE @advance
    LDA #$40
    STA $FC
@advance:
    LDA #$18
    STA $077E
    LDA PairBothAlive
    BEQ @award
    LDA #$04
    CMP PairPlayerState
    BEQ @display_only
    CMP PairPlayerState+1
    BEQ @display_only
@award:
    LDY #$23
    LDA #$FF
    STA $0139
    JSR $8D88
@display_only:
    LDA #$A4
    JMP $8D2F
ResetPairContactForm:
    STA PairPlayerForm,X
    STX ActiveActor
    JSR $DA8A
    LDX ActiveActor
    INC $0759
FinishPairContactEffect:
    DEX
    BPL NextPairContactEffect
    RTS
.if $ != $B714
    .error "Pair contact effects exceed their mapper span"
.endif

.pad $B714,$FF
CheckPairWarpMarker:
    LDA $0723
    BEQ $B713
    LDY ActiveActor
    LDA $00C3,Y
    AND $00A7,Y
    BNE $B713
    STA $0723
    INC $06D3
    JMP $CA1A

UpdatePairWaterCurrent:
    STA $0476
    LDA PairFrozen
    BNE $B76E
    LDX #$01
    JSR CheckPairWaterCurrent
    LDX #$00
CheckPairWaterCurrent:
    LDA PairPlayerLives,X
    BMI $B76E
.if $ != $B73F
    .error "Pair water current entry exceeds its mapper span"
.endif

.pad $B7CE,$FF
FlagpoleActor = $070F
FlagpoleSlot = $05
FlagpoleY = $CA
FlagpoleBottom = $AA
FlagpoleActorBottom = $A2
FlagpoleFinishY = $9D
FlagpoleAdvance = $0723

UpdatePairFlagpole:
    LDX #$01
    JSR IsPairActorClimbingFlagpole
    BEQ @lower
    DEX
    JSR IsPairActorClimbingFlagpole
    BNE DrawPairFlagpole
@lower:
    LDX #$00
    LDA FlagpoleActor
    BNE @owner
    INX
@owner:
    STX ActiveActor
    LDA FlagpoleY
    CMP #FlagpoleBottom
    BCS FinishPairFlagpoleContact
    LDA PairPlayerY,X
    CMP #FlagpoleActorBottom
    BCS FinishPairFlagpoleContact
    LDA $0420
    ADC #$FF
    STA $0420
    LDA FlagpoleY
    ADC #$01
    STA FlagpoleY
    LDA $010C
    SEC
    SBC #$FF
    STA $010C
    LDA $010A
    SBC #$01
    STA $010A

DrawPairFlagpole:
    LDX #FlagpoleSlot
    STX PairObjectIndex
    JSR $F3A3
    JMP $E7AD

IsPairActorClimbingFlagpole:
    LDA PairPlayerState,X
    CMP #$04
    BNE @done
    LDA PairPlayerFloat,X
    CMP #$03
@done:
    RTS

FinishPairFlagpoleContact:
    LDY $010E,X
    BMI @test_partner
    TYA
    ORA #$80
    STA $010E,X
    LDA $B7C4,Y
    LDX $B7C9,Y
    STA $0134,X
    JSR $BBF3
@test_partner:
    LDA PairBothAlive
    BEQ @walk
    LDX #$00
    JSR IsPairActorClimbingFlagpole
    BNE DrawPairFlagpole
    INX
    JSR IsPairActorClimbingFlagpole
    BNE DrawPairFlagpole
    LDA #FlagpoleFinishY
    CMP PairPlayerY
    BCS DrawPairFlagpole
    CMP PairPlayerY+1
    BCS DrawPairFlagpole
    INC FlagpoleAdvance
@walk:
    LDA #$05
    STA PairPlayerState
    STA PairPlayerState+1
    BNE DrawPairFlagpole
.if $ != $B863
    .error "Pair flagpole adapter exceeds its mapper span"
.endif

.pad $B867,$FF
SpringPhase = $070D
SpringHoldTimer = $077C
SpringLaunchImpulse = $06D7
SpringRestY = $3F
SpringObjectY = $C5
SpringObjectPose = $26
SpringPoseTable = $B863
PairPlayerVerticalSpeed = $56
PairPreviousButtons = $0151

UpdatePairSpring:
    JSR $F3E1
    JSR UpdatePairSpringContacts
    JSR $F3A6
    JSR $EA88
    JMP $D7A4

UpdatePairSpringContacts:
    LDX #$01
    JSR AdvancePairSpringContact
    LDX #$00
AdvancePairSpringContact:
    STX ActiveActor
    LDA PairFrozen
    BNE @check_timer
    LDA PairPlayerLives,X
    BMI @return
    LDY SpringPhase,X
    BEQ @check_timer
    DEY
    TYA
    AND #$02
    BNE @extend
    INC PairPlayerY,X
    INC PairPlayerY,X
    JMP @pose
@extend:
    DEC PairPlayerY,X
    DEC PairPlayerY,X
@pose:
    LDX PairObjectIndex
    LDA SpringRestY,X
    CLC
    ADC SpringPoseTable,Y
    STA SpringObjectY,X
    LDA SpringPoseTable,Y
    LSR A
    LSR A
    LSR A
    STA SpringObjectPose,X
    LDX ActiveActor
    CPY #$01
    BCC @release
    LDA PairPlayerPad,X
    AND #$80
    BEQ @release
    AND PairPreviousButtons,X
    BNE @release
    LDA #$F4
    STA SpringLaunchImpulse,X
@release:
    CPY #$03
    BNE @check_timer
    LDA SpringLaunchImpulse,X
    STA PairPlayerVerticalSpeed,X
    LDA #$00
    STA SpringPhase,X
@check_timer:
    LDA SpringPhase,X
    BEQ @return
    LDA SpringHoldTimer,X
    BNE @return
    LDA #$04
    STA SpringHoldTimer,X
    INC SpringPhase,X
@return:
    LDX PairObjectIndex
    RTS
.if $ != $B8E9
    .error "Pair spring adapter exceeds its mapper span"
.endif

.pad $B984,$FF
    RTS
BubbleSpawnRandomMasks:
    .db %00001111, %00000111
UpdatePairBubbleSlots:
    LDX #$02
.if $ != $B989
    .error "Pair bubble loop setup exceeds its mapper span"
.endif

.pad $B9DA,$FF
    BNE $B9F1
.if $ != $B9DC
    .error "Pair enemy draw exit exceeds its mapper span"
.endif

.pad $B9E9,$FF
    STX PairObjectIndex
.if $ != $B9EB
    .error "Pair enemy geometry slot exceeds its mapper span"
.endif

.pad $BA08,$FF
    JSR $F533
.if $ != $BA0B
    .error "Pair enemy targeting exceeds its mapper span"
.endif

.pad $BA21,$FF
CheckOtherEnemyTarget:
    LDA $0392,X
    EOR #$01
    TAY
    LDA PairPlayerLives,Y
    BMI $BA37
    JSR $E3B9
.if $ != $BA2F
    .error "Pair enemy target check exceeds its mapper span"
.endif

.pad $BA59,$FF
    JMP $EA88
    JMP $CA1A
.if $ != $BA5F
    .error "Pair enemy graphics tail exceeds its mapper span"
.endif

.pad $BAAA,$FF
    JSR $F5B6
.if $ != $BAAD
    .error "Pair object index conversion exceeds its mapper span"
.endif

.pad $BAFE,$FF
    LDX PairObjectIndex
DrawPairAuxiliary:
    JSR $F3DA
    JSR $F39C
    JSR $E4AF
    JMP $E743
.if $ != $BB0C
    .error "Pair auxiliary draw tail exceeds its mapper span"
.endif

.pad $BB66,$FF
    RTS
AdvancePairAuxiliary:
    LDX #$08
    LDA $34,X
    BEQ $BBBF
    STX PairObjectIndex
    BPL $BB77
.if $ != $BB71
    .error "Pair auxiliary entry exceeds its mapper span"
.endif

.pad $BB86,$FF
    BCC $BB8A
    INC $7F,X
.if $ != $BB8A
    .error "Pair auxiliary carry exceeds its mapper span"
.endif

.pad $BB94,$FF
    BEQ $BBBF
    JSR $F5B6
.if $ != $BB99
    .error "Pair auxiliary motion entry exceeds its mapper span"
.endif

.pad $BBD6,$FF
    LDX ActiveActor
.if $ != $BBD8
    .error "Coin counter owner restore exceeds its mapper span"
.endif

.pad $BC3C,$FF
    STX $0E
    LDX ActiveActor
    LDA PairPlayerForm,X
    LDX $0E
.if $ != $BC44
    .error "Pair block form lookup exceeds its mapper span"
.endif

.pad $BC5E,$FF
    BPL $BC83
.if $ != $BC60
    .error "Pair block state dispatch exceeds its mapper span"
.endif

.pad $BCB7,$FF
    JMP $D7A4
.if $ != $BCBA
    .error "Pair block graphics continuation exceeds its mapper span"
.endif

.pad $BCC0,$FF
    LDY PairPlayerForm,X
    BEQ @slot
    LDA #$12
@slot:
    LDX $03EF
.if $ != $BCC9
    .error "Pair brick selector exceeds its mapper span"
.endif

.pad $BCE3,$FF
    LDX ActiveActor
.if $ != $BCE5
    .error "Pair brick collision owner exceeds its mapper span"
.endif

.pad $BCED,$FF
    LDX $03EF
.if $ != $BCF0
    .error "Pair brick collision slot exceeds its mapper span"
.endif

.pad $BD15,$FF
    LDX $03EF
.if $ != $BD18
    .error "Pair brick tile update exceeds its mapper span"
.endif

.pad $BD24,$FF
    STX $0E
    LDX ActiveActor
.if $ != $BD28
    .error "Pair brick animation owner exceeds its mapper span"
.endif

.pad $BD37,$FF
CheckPairBrickHeight:
    LDA PairPlayerForm,X
    BNE @position
    INY
@position:
    LDA PairPlayerY,X
    LDX $0E
    CLC
    ADC $BCBB,Y
    AND #$F0
    STA $CF,X
    LDY #$01
@actor:
    LDA $0024,Y
    BNE @next
    JSR $F5C2
    LDA #$0C
    JSR $F4F6
    BNE @next
    LDA PairPlayerY,X
    SEC
    SBC $00C3,Y
    CMP #$22
    BCS @next
    LDA #$FD
    STA $0056,Y
@next:
    LDX $03EF
    DEY
    BPL @actor
.if $ != $BD6E
    .error "Pair brick bounce checks exceed their mapper span"
.endif

.pad $BD86,$FF
    LDY ActiveActor
.if $ != $BD88
    .error "Pair block origin owner exceeds its mapper span"
.endif

.pad $BDA9,$FF
    LDY ActiveActor
.if $ != $BDAB
    .error "Pair brick bounce owner exceeds its mapper span"
.endif

.pad $BDDC,$FF
SpawnPairBrickObject:
    LDA $1B
    CMP #$32
    BEQ @scan_slots
    CMP #$2F
    BNE $BE0A
@fallback:
    JMP $BB0C
@scan_slots:
    LDY #$04
@slot:
    LDA $000F,Y
    BEQ @spawn
    DEY
    BPL @slot
    BMI @fallback
@spawn:
    STX $0E
    LDX #$05
    LDA #$01
    JSR $C602
    LDA $1B
    STA $0016,Y
    LDA $44
    STA $003F,Y
    LDX $0E
.if $ != $BE0A
    .error "Pair brick object spawn exceeds its mapper span"
.endif

.pad $BE1D,$FF
    JMP $B8E9
.if $ != $BE20
    .error "Pair power-up geometry entry exceeds its mapper span"
.endif

.pad $BE48,$FF
    LDX ActiveActor
.if $ != $BE4A
    .error "Pair head-bump recoil owner exceeds its mapper span"
.endif

.pad $BE6E,$FF
    JSR $8A5E
    LDX $03EF
    JMP $BB25
.if $ != $BE77
    .error "Pair bump coin tail exceeds its mapper span"
.endif

.pad $BEA8,$FF
AdvancePairBrickSlots:
    BEQ $BEA5
    STX PairObjectIndex
    AND #$0F
    PHA
    TAY
    JSR $F5C2
    DEY
    BEQ $BEE5
    JSR $BFCB
    JSR $BF3D
    JSR $F5DA
    JSR $BFCB
    JSR $BF3D
.if $ != $BEC5
    .error "Pair brick slots exceed their mapper span"
.endif

.pad $BF06,$FF
    LDA $03ED,X
    BEQ $BF2C
    LDA $0301
    BNE $BF2C
.if $ != $BF10
    .error "Pair tile restore readiness exceeds its mapper span"
.endif

.pad $BF31,$FF
    INX
    JSR $BF3D
    LDX PairObjectIndex
    RTS

CheckPairSpringHorizontalMotion:
    LDA SpringPhase,X
    BNE $BF7A
.if $ != $BF3D
    .error "Pair horizontal spring guard exceeds its mapper span"
.endif

.pad $BF7B,$FF
CheckPairOwnerVerticalMotion:
    LDX ActiveActor
    LDA PairFrozen
    BNE @setup
    LDA SpringPhase,X
    BNE $BF7A
@setup:
    LDA $0707,X
    STA $00
.if $ != $BF8B
    .error "Pair vertical spring guard exceeds its mapper span"
.endif

.pad $BF99,$FF
    BNE $BFBD
    LDY #$00
    .db $2C ; BIT skips the alternate immediate load.
    LDY #$01
    INX
.if $ != $BFA1
    .error "Pair vertical mode selection exceeds its mapper span"
.endif

.pad $BFB4,$FF
    .db $2C ; BIT skips LDY #$0F for the preceding motion entry.
.if $ != $BFB5
    .error "Pair vertical mode skip exceeds its mapper span"
.endif
