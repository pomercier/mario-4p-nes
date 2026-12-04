; Fixed-bank drawing adapters for the native player pair.
AnimationActor = $EE
AnimationObject = $0B
AnimationOam = $EB
AnimationOamPage = $0200
AnimationObjectOam = $01C8
AnimationInjuryTimer = $0798
AnimationFrameCounter = $09
AnimationActorState = $0C
AnimationTransformTimer = $070B
AnimationSwimming = $014F
AnimationMovement = $24
AnimationForm = $E5
AnimationThrowTimer = $0711
AnimationPose = $045D
AnimationInterval = $0772
AnimationFrame = $06C9
AnimationDirections = $E0
AnimationXSpeed = $3D
AnimationHiddenY = $F8
AnimationOamStride = 4
AnimationRowWidth = 2 * AnimationOamStride
AnimationHideSixSprites = $E852
AnimationDrawActor = $F0E0
AnimationSelectPose = $F146
AnimationSelectMorph = $F14C
AnimationDrawRows = $F20E
AnimationDrawNextRows = $F238
AnimationDrawTiles = $F239
AnimationSelectIdlePose = $F286
AnimationPoses = $EFEB
AnimationMorphSequence = $F2FB
AnimationMorphSmall = $F332
AnimationSlotTwoSprites = $83A0
AnimationSlotThreeSprites = $83A6
AnimationSlotFourSprites = $839C
AnimationHorizontalMask = $F456
AnimationEnemyOffscreen = $03D2
AnimationObjectScreenY = $03B9
AnimationObjectMotion = $34
AnimationShotMotion = $2C
AnimationSlotAttribute = 2
AnimationFlipHorizontal = $40
AnimationFlipVertical = $80
AnimationBoxOffset = $FDE0
AnimationFireballSlot = $F5C8
AnimationTransientSlot = $F5C2
AnimationBoxPosition = $E51A
AnimationBoxClip = $E556
AnimationEnemyFlags = $26
AnimationEnemyContactActor = $0157
AnimationEnemyTargetActor = $0392
AnimationEnemyProbeTarget = $F547
AnimationChooseEnemyActor = $F533
AnimationAlignEnemyY = $E3CB

.pad $E262,$FF
    BCS $E22A

.pad $E27B,$FF
    JSR AnimationEnemyProbeTarget

.pad $E2C0,$FF
    LDA AnimationEnemyContactActor,X
    STA AnimationEnemyTargetActor,X

.pad $E2F0,$FF
    BPL $E2F5

.pad $E318,$FF
    JMP AnimationAlignEnemyY

.pad $E334,$FF
    JSR AnimationChooseEnemyActor

.pad $E34A,$FF
    BMI $E351
    LDA #0
    STA AnimationEnemyFlags,X
    RTS

.pad $E363,$FF
    BPL $E369
    ORA #$40
    BNE $E36C

.pad $E39A,$FF
    BPL $E3A0

.pad $E3B2,$FF
CompareEnemyToSelectedActor:
    LDY #1
    STY $02
    LDY AnimationEnemyTargetActor,X
.if $ != $E3B9
    .error "Enemy target comparison exceeds its mapper span"
.endif

.pad $E3C6,$FF
    LDY $02
    ORA #0
.if $ != $E3CA
    .error "Enemy target comparison exit exceeds its mapper span"
.endif

.pad $E471,$FF
    STA AnimationShotMotion,X
.if $ != $E473
    .error "Projectile state exceeds its mapper span"
.endif

.pad $E4A8,$FF
PrepareFireballBox:
    JSR AnimationFireballSlot
    LDY #2
    BNE PlaceTransientBox
PrepareOtherTransientBox:
    JSR AnimationTransientSlot
    LDY #6
PlaceTransientBox:
    JSR AnimationBoxPosition
    JMP AnimationBoxClip
.if $ != $E4BA
    .error "Transient box adapters exceed their mapper span"
.endif

.pad $E4C0,$FF
    BNE $E4C8

.pad $E4E6,$FF
    BEQ PlaceVisibleEnemyBox
PlaceMaybeVisibleEnemyBox:
    LDA $A9,X
    CMP #2
    BCS InvalidateEnemyBox
    INX
    INX
    JSR AnimationHorizontalMask
    DEX
    DEX
    CMP #$FE
    BCS KeepOrInvalidateEnemyBox
PlaceVisibleEnemyBox:
    INX
    INX
    LDY #1
    JSR AnimationBoxPosition
    JMP AnimationBoxClip
KeepOrInvalidateEnemyBox:
    LDA $0462
    BEQ $E519
InvalidateEnemyBox:
    LDY AnimationBoxOffset,X
.if $ != $E50B
    .error "Enemy box visibility adapter exceeds its mapper span"
.endif

.pad $E526,$FF
    LDY AnimationBoxOffset,X
.if $ != $E529
    .error "Box slot lookup exceeds its mapper span"
.endif

.pad $E5FA,$FF
PrepareEnemyTileProbe:
    LDA #0
    LDY #$15
    INX
    INX
    BNE $E609
PrepareFireballTileProbe:
    LDY #$1A
    JSR AnimationFireballSlot
.if $ != $E607
    .error "Tile probe adapters exceed their mapper span"
.endif

.pad $E652,$FF
    LDX AnimationActor
.if $ != $E654
    .error "Actor tile probe entry exceeds its mapper span"
.endif

.pad $E6A4,$FF
    PHA
    LDA #3 * AnimationRowWidth
    JSR AnimationSlotThreeSprites
    PLA
.if $ != $E6AB
    .error "Three-row reservation exceeds its mapper span"
.endif

.pad $E743,$FF
ReserveVisibleBouncingObject:
    LDA $03D7
    AND #$FC
    BNE ClearBouncingObject
    JSR AnimationSlotTwoSprites
.if $ != $E74D
    .error "Bouncing object reservation exceeds its mapper span"
.endif

.pad $E79D,$FF
    RTS
ClearBouncingObject:
    LDA #0
    STA AnimationObjectMotion,X
.if $ != $E7A2
    .error "Bouncing object exit exceeds its mapper span"
.endif

.pad $E7AD,$FF
ReserveVisibleSpring:
    LDA AnimationEnemyOffscreen
    AND #$0E
    BNE $E819
    LDA #3 * AnimationOamStride
    JSR AnimationSlotThreeSprites
.if $ != $E7B9
    .error "Spring reservation exceeds its mapper span"
.endif

.pad $E7D2,$FF
    CLC
    ADC #8

.pad $E7F4,$FF
SelectSpringActorFrame:
    LDX #0
    LDA $070F,X
    BNE @frame
    INX
    LDA $070F,X
    BEQ $E819
@frame:
    LDA $010A
    STA $02
    JSR AnimationSlotTwoSprites
.if $ != $E809
    .error "Spring frame adapter exceeds its mapper span"
.endif

.pad $E81B,$FF
AnimationSkipOffscreen:
    RTS
SetupNativePlatformDraw:
    LDA $C5,X
    STA AnimationObjectScreenY
    LDA AnimationEnemyOffscreen
    BMI AnimationSkipOffscreen
    INX
    INX
    JSR AnimationHorizontalMask
    STA $02
.if $ != $E82D
    .error "Platform screen adapter exceeds its mapper span"
.endif

.pad $E836,$FF
DrawNativePlatformTiles:
    STA $00
    LDA #2
    STA $01
    LDX #5
    LDA $0A
    CMP #3
    BEQ @short_platform
    LDA $06CC
    BEQ @draw
@short_platform:
    LDX #3
@draw:
    LDA #0
    STA $03
    JMP $D2D0
.if $ != AnimationHideSixSprites
    .error "Platform tile drawer exceeds its mapper span"
.endif

.pad $E891,$FF
    RTS
    JSR AnimationSlotTwoSprites
.if $ != $E895
    .error "Two-sprite reservation exceeds its mapper span"
.endif

.pad $E8B4,$FF
    ORA #$60
    STA AnimationOamPage + AnimationOamStride + 1,Y
    STA AnimationOamPage + 1,Y
.if $ != $E8BC
    .error "Animated sprite pair exceeds its mapper span"
.endif

.pad $E8DB,$FF
    JSR $839C
    STY AnimationOam
.if $ != $E8E0
    .error "Object sprite reservation exceeds its mapper span"
.endif

.pad $EADB,$FF
    LDX AnimationObject
    CMP #$32
    BNE @selected
    LDY $26,X
    LDA $EA83,Y
    LDY #3
@selected:
    STA $EF
    STY $EC
.if $ != $EAEC
    .error "Enemy display selection exceeds its mapper span"
.endif

.pad $EB2E,$FF
    LDX $EA4B,Y

.pad $EB7A,$FF
    BNE $EBCC

.pad $EC32,$FF
    JSR $F5CE

.pad $EC49,$FF
    LDA #3 * AnimationRowWidth
    JSR AnimationSlotThreeSprites
    STY AnimationOam
.if $ != $EC50
    .error "Enemy OAM reservation exceeds its mapper span"
.endif

.pad $EC87,$FF
    JSR AnimationFireballSlot

.pad $ED4E,$FF
    BNE ClipNativeEnemyRows

.pad $ED64,$FF
ClipNativeEnemyRows:
    LDA AnimationEnemyOffscreen
    LSR A
    LSR A
    LSR A
    BCC @column0
    TAX
    LDA #AnimationOamStride
    JSR $EDB1
@column0:
    LSR A
    BCC @bottom
    TAX
    LDA #0
    JSR $EDB1
@bottom:
    LSR A
    LSR A
    BCC @middle
    TAX
    LDA #2 * AnimationRowWidth
    JSR $EDA8
    TXA
@middle:
    LSR A
    BCC @top
    TAX
    LDA #AnimationRowWidth
    JSR $EDA8
    TXA
@top:
    LSR A
    LDX AnimationObject
.if $ != $ED93
    .error "Enemy clipping exceeds its mapper span"
.endif

.pad $EDA4,$FF
    JMP $CA1A
    RTS

.pad $EDBB,$FF
    TXA

.pad $EDD2,$FF
    JSR AnimationSlotFourSprites
    STY AnimationOam

.pad $EE54,$FF
    PHA
    JSR AnimationSlotFourSprites
    PLA

.pad $EEB2,$FF
    BPL $EEB9

.pad $EED1,$FF
DrawProjectileBurst:
    LDA #1
    STA $EC
    LDA AnimationShotMotion,X
    INC AnimationShotMotion,X
    LSR A
    AND #$07
    CMP #3
    BCS FinishProjectileBurst
    TAX
    JSR AnimationSlotFourSprites
    LDA $EECE,X
    INY
    JSR $E85A
    DEY
.if $ != $EEEC
    .error "Projectile burst adapter exceeds its mapper span"
.endif

.pad $EF16,$FF
SetProjectileBurstAttributes:
    LDX $EC
    BEQ @attributes
    LDX AnimationActor
@attributes:
    LDA ProjectileBurstAttributes,X
    STA AnimationOamPage + AnimationSlotAttribute,Y
    LDA ProjectileBurstAttributes+2,X
    STA AnimationOamPage + AnimationSlotAttribute + AnimationOamStride,Y
    LDA ProjectileBurstAttributes+4,X
    STA AnimationOamPage + AnimationSlotAttribute + AnimationRowWidth,Y
    LDA ProjectileBurstAttributes+6,X
    STA AnimationOamPage + AnimationSlotAttribute + AnimationRowWidth + AnimationOamStride,Y
    LDX AnimationObject
    RTS
FinishProjectileBurst:
    LDA #0
    STA AnimationShotMotion,X
    RTS
ProjectileBurstAttributes:
    ; Both palettes use the same four quadrants of the burst.
    .db 2, 1
    .db AnimationFlipVertical | 2, AnimationFlipVertical | 1
    .db AnimationFlipHorizontal | 2, AnimationFlipHorizontal | 1
    .db AnimationFlipHorizontal | AnimationFlipVertical | 2, AnimationFlipHorizontal | AnimationFlipVertical | 1
    LDA #3 * AnimationRowWidth
    JSR AnimationSlotThreeSprites
.if $ != $EF49
    .error "Projectile burst attributes exceed their mapper span"
.endif

.pad $EFC3,$FF
    LDA $00A7,Y
    TAY
    DEY
    BNE $EFEA
    LDA $03D4
    AND #$08
    BNE $EFEA
    JSR $83A4
.if $ != $EFD4
    .error "Bubble screen check exceeds its mapper span"
.endif

.pad $F0CD,$FF
    ; The swimming-foot lookup has only selectors 0 and 1. Preserve its
    ; unused two-byte padding as one zero-page NOP with no writes.
    .db $04, $24
HideActorSprite:
    JSR AnimationHideSixSprites
    STA AnimationOamPage + 3 * AnimationRowWidth,Y
    STA AnimationOamPage + 3 * AnimationRowWidth + AnimationOamStride,Y
AnimationDrawDone:
    RTS

DrawNativePair:
    LDX #1
    JSR AnimationDrawActor
    LDX #0
.if $ != AnimationDrawActor
    .error "Native pair drawing exceeds its mapper span"
.endif

.pad $F0ED,$FF
DrawLiveNativeActor:
    LDX AnimationActor
    LDY AnimationObjectOam,X
    STY AnimationOam
    LDA AnimationInjuryTimer,X
    BEQ @visible
    LDA AnimationFrameCounter
    LSR A
    BCS HideActorSprite
@visible:
    LDA AnimationActorState,X
    CMP #$0B
    BEQ DrawDeadNativeActor
    LDA AnimationTransformTimer,X
    BNE AnimationSelectMorph
    LDY AnimationSwimming,X
    BEQ AnimationSelectPose
    LDA AnimationMovement,X
.if $ != $F110
    .error "Live native actor drawing exceeds its mapper span"
.endif

.pad $F122,$FF
SelectNativeSwimmingFoot:
    LDY AnimationOam
    BCS @slot
    INY
    INY
    INY
    INY
@slot:
    STX $0E
    LDX AnimationActor
    LDA AnimationForm,X
    LDX $0E
    CMP #0
    BNE $F13F
.if $ != $F136
    .error "Native swimming foot adapter exceeds its mapper span"
.endif

.pad $F152,$FF
DrawDeadNativeActor:
    LDA #$B0
DrawNativeActorPose:
    STA AnimationPose,X
    LDA AnimationThrowTimer,X
    BEQ DrawNativeFullPose
    CMP AnimationInterval,X
    LDA #0
    STA AnimationThrowTimer,X
    BCC DrawNativeFullPose
    LDA AnimationInterval,X
    STA AnimationThrowTimer,X
    LDA AnimationDirections,X
    AND #$03
    ORA AnimationXSpeed,X
    BEQ DrawNativeStationaryThrow
    LDA AnimationPose,X
    PHA
    LDA #$58
    STA AnimationPose,X
    LDA #3
    JSR AnimationDrawRows
    INC $07
    PLA
    CLC
    ADC #$06
    JSR AnimationDrawNextRows
    BEQ FinalizeNativeActor

DrawNativeStationaryThrow:
    LDA #$58
    STA AnimationPose,X
DrawNativeFullPose:
    LDA #4
    JSR AnimationDrawRows
FinalizeNativeActor:
.if $ != $F197
    .error "Native actor pose drawing exceeds its mapper span"
.endif

.pad $F19A,$FF
    LDY AnimationActor
.if $ != $F19C
    .error "Native actor clip selector exceeds its mapper span"
.endif

.pad $F19F,$FF
ClipNativeActorRows:
    LDY AnimationOam
    ; The four high bits of the offscreen mask correspond to two sprites a row.
    ASL A
    BCC @row1
    TAX
    LDA #AnimationHiddenY
    STA AnimationOamPage + AnimationOamStride,Y
    STA AnimationOamPage,Y
    TXA
@row1:
    ASL A
    BCC @row2
    TAX
    LDA #AnimationHiddenY
    STA AnimationOamPage + AnimationRowWidth + AnimationOamStride,Y
    STA AnimationOamPage + AnimationRowWidth,Y
    TXA
@row2:
    ASL A
    BCC @row3
    TAX
    LDA #AnimationHiddenY
    STA AnimationOamPage + 2 * AnimationRowWidth + AnimationOamStride,Y
    STA AnimationOamPage + 2 * AnimationRowWidth,Y
    TXA
@row3:
    ASL A
    BCC @return
    LDA #AnimationHiddenY
    STA AnimationOamPage + 3 * AnimationRowWidth + AnimationOamStride,Y
    STA AnimationOamPage + 3 * AnimationRowWidth,Y
@return:
    RTS
.if $ != $F1D4
    .error "Native actor clipping exceeds its mapper span"
.endif

.pad $F1D4,$FF
AnimationIntermissionY = $58
AnimationIntermissionX = $60
AnimationIntermissionRows = 4
AnimationPlayerMode = $076F
IntermissionActor0:
    .db AnimationIntermissionY, 1, 0, AnimationIntermissionX, $FF, AnimationIntermissionRows
IntermissionActor1:
    .db AnimationIntermissionY + AnimationRowWidth * AnimationIntermissionRows, 1, 1, AnimationIntermissionX, $FF, AnimationIntermissionRows
DrawNativeIntermissionActors:
    LDX #5
@copy_first:
    LDA IntermissionActor0,X
    STA $02,X
    DEX
    BPL @copy_first
    LDY #4
    JSR DrawNativeIntermissionActor
    LDA AnimationPlayerMode
    BEQ ReturnNativeIntermission
    LDX #5
@copy_second:
    LDA IntermissionActor1,X
    STA $02,X
    DEX
    BPL @copy_second
    LDY #$24
DrawNativeIntermissionActor:
    LDX #$B8
    JSR AnimationDrawTiles
    LDA AnimationOamPage - 2,Y
    EOR #AnimationFlipHorizontal
    STA AnimationOamPage - 2,Y
ReturnNativeIntermission:
    RTS
.if $ != AnimationDrawRows
    .error "Native intermission drawing exceeds its mapper span"
.endif

    STA $07
    LDX AnimationActor
    LDA $03AD
.if $ != $F215
    .error "Native row setup exceeds its mapper span"
.endif

.pad $F233,$FF
LoadNativeActorTiles:
    LDY AnimationOam
    LDA AnimationPose,X
    TAX
.if $ != AnimationDrawTiles
    .error "Native tile selection exceeds its mapper span"
.endif

.pad $F263,$FF
CheckNativeIdlePose:
    TAY
    BEQ AnimationSelectIdlePose
CheckNativeMovementPose:
    LDY #6
    LDA $045B,X
    BNE AnimationSelectIdlePose
    LDY #2
    LDA AnimationDirections,X
    AND #$03
    ORA AnimationXSpeed,X
.if $ != $F275
    .error "Native movement pose selector exceeds its mapper span"
.endif

.pad $F2BD,$FF
    BMI AdvanceNativeWalkFrame
NativeAnimationTileOffset:
    LDA AnimationFrame,X
    ASL A
    ASL A
    ASL A
    ADC AnimationPoses,Y
    RTS
AdvanceNativeWalkFrame:
    LDA #3
    BNE $F2CF
.if $ != $F2CD
    .error "Native animation offset exceeds its mapper span"
.endif

.pad $F2F3,$FF
    BNE $F2FA
.if $ != $F2F5
    .error "Native form selector exceeds its mapper span"
.endif

.pad $F31D,$FF
    STA AnimationTransformTimer,X
    TAY
StoreNativeMorphFrame:
    TYA
    STA AnimationFrame,X
SelectNativeMorphFrame:
    LDA AnimationForm,X
    BEQ AnimationMorphSmall
    LDA AnimationMorphSequence,Y
    ASL A
    ASL A
    ASL A
    ADC #$B8
.if $ != $F331
    .error "Native morph frame exceeds its mapper span"
.endif

.pad $F343,$FF
    LDX AnimationActor
    RTS
    LDX AnimationActor
.if $ != $F348
    .error "Native actor attribute adapter exceeds its mapper span"
.endif

.pad $F3C9,$FF
    LDX AnimationObject
    RTS
.if $ != $F3CC
    .error "Native relative position exit exceeds its mapper span"
.endif

.pad $F3EF,$FF
    LDX AnimationActor
    TXA
.if $ != $F3F2
    .error "Native actor offscreen entrance exceeds its mapper span"
.endif

.pad $F419,$FF
    LDA $07
    CMP #$20
.if $ != $F41D
    .error "Native vertical screen threshold exceeds its mapper span"
.endif

.pad $F428,$FF
    ADC #4
    TAX
NativeVerticalOffscreenMask:
    LDA $F494,X
    BNE @publish
    LDX $04
    DEY
    BPL $F3FF
@publish:
    ASL A
    ASL A
    ASL A
    ASL A
    ORA $00
    LDY $01
    STA $03D0,Y
    LDX AnimationObject
    RTS
.if $ != $F443
    .error "Native vertical screen mask exceeds its mapper span"
.endif

.pad $F475,$FF
    LDA $07
    CMP #$38
.if $ != $F479
    .error "Native horizontal screen threshold exceeds its mapper span"
.endif

.pad $F484,$FF
    ADC #8
    TAX
.if $ != $F487
    .error "Native horizontal screen index exceeds its mapper span"
.endif

.pad $F4A2,$FF
DrawNativeEnemyTileRow:
    LDA $E949,X
    STA $00
    LDA $E94A,X
DrawNativeTileRow:
    STA $01
    LDA $03
    AND #2
    BEQ @forward
    LDA $00
    STA AnimationOamPage + AnimationOamStride + 1,Y
    LDA $01
    STA AnimationOamPage + 1,Y
    LDA #AnimationFlipHorizontal
    BNE @attributes
@forward:
    LDA $00
    STA AnimationOamPage + 1,Y
    LDA $01
    STA AnimationOamPage + AnimationOamStride + 1,Y
    LDA #0
@attributes:
    ORA $04
    STA AnimationOamPage + AnimationSlotAttribute,Y
    STA AnimationOamPage + AnimationOamStride + AnimationSlotAttribute,Y
    LDA $02
    STA AnimationOamPage,Y
    STA AnimationOamPage + AnimationOamStride,Y
    CLC
    ADC #8
    STA $02
    LDA $05
    STA AnimationOamPage + 3,Y
    CLC
    ADC #8
    STA AnimationOamPage + AnimationOamStride + 3,Y
    TYA
    CLC
    ADC #AnimationRowWidth
    TAY
    INX
    INX
    RTS
.if $ != $F4F4
    .error "Native tile row writer exceeds its mapper span"
.endif
