; Paired platform passengers use their own contact and coordinate slots.
PlatformContacts0 = $03A1
PlatformContacts1 = $03A7
PlatformDx = $00
ActorX = $008B
ActorPage = $006F
ActorCarryDx = $039E
PlatformState = $3F
SyncPassengers = $DDCE
PlacePassenger = $DDD8
MovePlatform = $BF30
AcceleratePlatform = $CBD9
LimitPlatformMotion = $CBF8
AdvancePlatformGravity = $D789
ApplyPlatformGravity = $BFB2
EnemySlot = $0B
PairActor = $EE
PairMotionFrozen = $DF
ActorForms = $E5
EnemyKind = $16
LinkedPlatform = $26
PlatformY = $C5
PlatformYPage = $A9
PlayerY = $00C3
PlayerYPage = $00A7
PlayerVerticalSpeed = $0056
PlayerYFraction = $0439
PairActorState = $000C
TerrainFloatState = $24
RelativePlayerX = $03D0
RenderPlatformFlags = $03D2
PlatformRenderSlot = $FDE2
ProbeBoxLeft = $04A0
ProbeBoxTop = $04A1
ProbeBoxRight = $04A2
ProbeBoxBottom = $04A3
ProbeBoxActor = $01
ProbeBoxPlatform = $0E
ProbeBoxSegment = $06
PassengerOffscreen = $F3E1
PassengerRelative = $F3A6
EnemyRelative = $F3A3
CullEnemyPlatform = $D7A4

.pad $C93D,$FF
InactiveEnemy:
    RTS

.pad $C99A,$FF
EndFishMovement:
    RTS
TickFallingContact:
    JSR $D27A
    JSR EnemyRelative
    JSR $E4BA
    JSR $D977
    JMP CullEnemyPlatform

TickSegmentedPlatform:
    JSR PassengerOffscreen
    LDY #$01
    JSR PrepareSegmentProbe
    LDY #$00
    JSR PrepareSegmentProbe
    JSR PassengerRelative
    JSR $EF44
    JSR AdvancePlatformGravity
    LDY PlatformContacts0,X
    BEQ @second
    JSR PlaceOffsetPassenger
@second:
    LDY PlatformContacts1,X
    BEQ @done
    INC PairActor
    JSR PlaceOffsetPassenger
@done:
    JMP CullEnemyPlatform
PrepareSegmentProbe:
    STY PairActor
    JSR PassengerRelative
    JSR $E4C2
    JMP DetectSegmentedPlatform

ClearPlatformContacts:
    LDA #$FF
ClearPlatformContactSlots:
    STA PlatformContacts0,X
    STA PlatformContacts1,X
    RTS

TickPairedPlatform:
    JSR EnemyRelative
    JSR $E4E8
    JSR DetectPlatformPassengers
    LDA PairMotionFrozen
    BNE @draw
    JSR DispatchPlatformMotion
    LDX EnemySlot
@draw:
    JSR PassengerRelative
    JSR $E81C
    JMP CullEnemyPlatform
DispatchPlatformMotion:
    LDA EnemyKind,X
    SEC
    SBC #$24
    JSR $8C73
.if $ != $CA0C
    .error "Platform update dispatch exceeds its mapper span"
.endif

.pad $CAE2,$FF
SelectEnemyMotion:
    BIT $09
    BVS @apply
    LDY #$04
@apply:
    STY EnemySpeed,X
    LDA $038C,X
    BNE $CAF2
    JSR EnemyActorSelection

.pad $CB03,$FF
RequirePairOnscreen:
    LDA PairPlayerYPage
    CMP #$02
    BCS $CB77
    LDA PairPlayerYPage+1
    CMP #$02
    BCS $CB77

.pad $CB19,$FF
    BMI $CB44

.pad $CB58,$FF
    JMP MovePlatform

.pad $CB88,$FF
    JMP $CA1A

.pad $CC33,$FF
    LDA PairPlayerDirection,Y
    TAY

.pad $CC54,$FF
AdvanceEnemyWithDirection:
    LDA EnemyX,X
    DEY
    BNE @subtract
    CLC
    ADC EnemySpeed,X
    STA EnemyX,X
    BCC @done
    INC EnemyPage,X
@done:
    RTS
@subtract:
    SEC
    SBC EnemySpeed,X
    STA EnemyX,X
    BCS $CC6C
    DEC EnemyPage,X

.pad $CCBA,$FF
    LDY TargetActor,X
    LDA PlatformY,X
    CLC

.pad $CCDD,$FF
    .db %10000000

.pad $CDD0,$FF
FirebarAngle = $58
FirebarAngleFraction = $3F
FirebarAngularVelocity = $0388
FirebarClockwise = $013C
FirebarRenderAngle = $EF

AdvanceFirebarAngle:
    JSR PassengerOffscreen
    AND #$08
    BEQ @visible
    JMP CullEnemyPlatform
@visible:
    LDA PairMotionFrozen
    BNE @select_angle
    LDA FirebarAngleFraction,X
    LDY FirebarClockwise,X
    BNE @reverse
    CLC
    ADC FirebarAngularVelocity,X
    STA FirebarAngleFraction,X
    LDA FirebarAngle,X
    ADC #$00
    JMP @wrap
@reverse:
    SEC
    SBC FirebarAngularVelocity,X
    STA FirebarAngleFraction,X
    LDA FirebarAngle,X
    SBC #$00
@wrap:
    AND #$1F
    STA FirebarAngle,X
@select_angle:
    LDA FirebarAngle,X
    LDY EnemyKind,X
    CPY #$1F
    BCC @publish_angle
    CMP #$08
    BEQ @skip_axis
    CMP #$18
    BNE @publish_angle
@skip_axis:
    CLC
    ADC #$01
    STA FirebarAngle,X
@publish_angle:
    STA FirebarRenderAngle
.if $ != $CE17
    .error "Firebar rotation adapter exceeds its mapper span"
.endif

.pad $CF37,$FF
CommitFirebarContact:
    LDY $A7,X
    DEY
    BNE $CF4E
    LDA $04,X
    LDY #$01
    CMP $06
    BCS @injury
    INY
@injury:
    STY $1E
    STX PairActor
    JSR $DA85
    LDX PairActor
.if $ != $CF4E
    .error "Firebar contact adapter exceeds its mapper span"
.endif

.pad $D021,$FF
TargetActor = $0392
ActorHorizontalSpeed = $3D
ScrollRate = $076A
EnemyXSpeedChoice = $CFA8

SelectEnemyHorizontalSpeed:
    STX ProbeBoxPlatform
    LDA TargetActor,X
    TAX
    LDA ActorHorizontalSpeed,X
    BEQ @lookup
    LDA ScrollRate
    BEQ @lookup
    INY
    LDA ActorHorizontalSpeed,X
    CMP #$19
    BCC @check_kind
    LDA ScrollRate
    CMP #$02
    BCC @check_kind
    INY
@check_kind:
    LDX ProbeBoxPlatform
    LDA EnemyKind,X
    CMP #$12
    BNE @vertical
    LDA TargetActor,X
    TAX
    LDA ActorHorizontalSpeed,X
    BNE @lookup
@vertical:
    LDX ProbeBoxPlatform
    LDA $58,X
    BNE @lookup
    LDY #$00
@lookup:
    LDX ProbeBoxPlatform
    LDA EnemyXSpeedChoice,Y
.if $ != $D05C
    .error "Enemy speed selector exceeds its mapper span"
.endif

.pad $D13B,$FF
RefreshEnemyTarget:
    LDA $09
    BNE $D146
    STY $02
    JSR EnemyActorSelection
    LDY $02

.pad $D298,$FF
    BCS $D29C
    DEC EnemyPage,X

.pad $D2B3,$FF
DrawSegmentedEnemy:
    JSR PassengerOffscreen
    ASL A
    ASL A
    ASL A
    ASL A
    STA $02
    LDA #$51
    STA $00
    LDY #$02
    LDA $09
    AND #$02
    BEQ @attributes
    LDY #$82
@attributes:
    STY $01
    LDX #$02
    STX $03
@column:
    ASL $02
    BCS @advance
    JSR $83A4
    LDA $03B9
    STA $0200,Y
    LDA $00
    STA $0201,Y
    LDA $01
    STA $0202,Y
    LDA $03AE
    STA $0203,Y
@advance:
    LDA $03
    BEQ @next_x
    INC $00
@next_x:
    LDA $03AE
    CLC
    ADC #$08
    STA $03AE
    DEX
    BPL @column
    LDX EnemySlot
    RTS
.if $ != $D302
    .error "Segmented enemy draw adapter exceeds its mapper span"
.endif

.pad $D321,$FF
    LDA #$00
    STA $EC
    LDA EnemySpeed,X
    JMP $EEE0

.pad $D337,$FF
ChooseRandomPairActor:
    LDA $0461
    BEQ $D343
    LDA $07A7
    AND #$01

.pad $D3AF,$FF
ChooseAlternatingPairActor:
    LDA $0461
    BEQ $D3BA
    LDA $09
    AND #$01

.pad $D3D8,$FF
    BCS $D3E6

.pad $D3E9,$FF
    LDX #$03
    JSR $83A4

.pad $D498,$FF
BalanceMotionPending = $03
BalanceContact = $00
BalanceOriginalY = $04
BalanceDirection = $1E
BalanceFraction = $043B
BalanceSpeed = $58
BalanceFinishFrame = $D5FE
BalanceSettle = $D682
BalanceRelease = $D659
BalanceFreeMotion = $D68C
RemoveFallenPlatform = $CA1A
ApplyUpwardForce = $BFDD
ApplyDownwardForce = $BFDA
ExitBalanceTick = $D497
BalanceStopY = $2D
BalanceFloorY = $2F

TickBalancePlatform:
    LDA PlatformYPage,X
    CMP #$03
    BNE @linked
    JMP RemoveFallenPlatform
@linked:
    LDY LinkedPlatform,X
    BPL @contacts
    JMP SyncPassengers
@contacts:
    LDA #$00
    STA BalanceMotionPending
    STA PairActor
    LDA PlatformContacts0,X
    JSR TickBalanceContact
    LDA BalanceMotionPending
    BMI ExitBalanceTick
    INC PairActor
    LDY LinkedPlatform,X
    LDA PlatformContacts1,X

TickBalanceContact:
    STA BalanceContact
    LDA BalanceDirection,X
    BEQ @limits
    DEC BalanceMotionPending
    JMP BalanceFreeMotion

@limits:
    LDA #BalanceStopY
    CMP PlatformY,X
    BCC @linked_limit
    TYA
    CMP PlatformContacts0,X
    BEQ @release_first
    CMP PlatformContacts1,X
    BEQ @release_second
    LDA #BalanceFloorY
    STA PlatformY,X
    JMP BalanceSettle
@release_second:
    LDA #$01
    .db $2C  ; BIT absolute consumes the alternate entry's LDA immediate.
@release_first:
    LDA #$00
    STA PairActor
    DEC BalanceMotionPending
    JMP BalanceRelease

@linked_limit:
    CMP $00C5,Y
    BCC @contact
    TXA
    CMP PlatformContacts0,X
    BEQ @release_first
    CMP PlatformContacts1,X
    BEQ @release_second
    LDA #BalanceFloorY
    STA $00C5,Y
    JMP BalanceSettle

@contact:
    LDA PlatformY,X
    STA BalanceOriginalY
    LDA BalanceContact
    BPL @direct_force
    LDA PlatformContacts0,X
    AND PlatformContacts1,X
    BPL ExitBalanceTick
    LDA BalanceFraction,X
    CLC
    ADC #$05
    STA BalanceContact
    LDA BalanceSpeed,X
    ADC #$00
    BMI @downward
    BNE @upward
    LDA BalanceContact
    CMP #$0B
    BCC @settle
    BCS @upward
@direct_force:
    CMP EnemySlot
    BEQ @downward
@upward:
    JSR CheckOpposedBalance
    BEQ @weight_up
@force_up:
    JSR ApplyUpwardForce
    JMP @move
@weight_up:
    JSR CompareBalanceForms
    BEQ @settle
    ROL A
    EOR #$01
    JMP @choose_force
@weight_down:
    JSR CompareBalanceForms
    BEQ @settle
    ROL A
@choose_force:
    EOR PairActor
    ROR A
    BCS @force_down
    BCC @force_up
@settle:
    JSR BalanceSettle
    JMP @move
@downward:
    JSR CheckOpposedBalance
    BEQ @weight_down
@force_down:
    JSR ApplyDownwardForce
@move:
    DEC BalanceMotionPending
    LDY LinkedPlatform,X
    LDA BalanceOriginalY
    SEC
    SBC PlatformY,X
    CLC
    ADC $00C5,Y
    STA $00C5,Y
    JSR PlaceLinkedPassengers
.if $ != $D576
    .error "Balance movement entry exceeds its mapper span"
.endif

.include "balance_rope.asm"

ReleaseBalancePassenger:
    LDA PairActor
    STA $0157,X
    TYA
    TAX
    JSR PassengerOffscreen
    LDA #$06
    JSR $DB89
    STY ProbeBoxPlatform
    LDY PairActor
    LDA ActorX,Y
    SEC
    SBC $071C
    STA $0117,X
    LDA PlayerY,Y
    STA $011E,X
    LDY ProbeBoxPlatform
    LDA #$01
    STA BalanceDirection,X
ResetBalanceMotion:
    JSR $C3B1
    STA $0058,Y
    STA BalanceFraction,Y
    RTS
ApplyFreeBalanceMotion:
    TYA
    PHA
    JSR $BF97
    PLA
    TAX
    JSR $BF97
.if $ != $D696
    .error "Balance rope and release adapters exceed their mapper span"
.endif

PlaceBalancePassengers:
    JSR PlaceLinkedPassengers
    LDX EnemySlot
RestoreBalanceReturn:
    RTS
PlaceLinkedPassengers:
    LDX EnemySlot
    LDA PlatformContacts1,X
    BMI @first
    TAX
    LDY #$01
    JSR PlacePassenger
@first:
    LDX EnemySlot
    LDA PlatformContacts0,X
    BMI RestoreBalanceReturn
    TAX
    LDY #$00
    JMP PlacePassenger

CheckOpposedBalance:
    LDA PlatformContacts0,Y
    CMP PlatformContacts1,Y
    BEQ OpposedBalance
    LDA PairActor
    BEQ @check_second
    TYA
    CMP PlatformContacts0,Y
    BEQ ReturnBalanceLoad
    TXA
    CMP PlatformContacts0,X
    RTS
@check_second:
    TYA
    CMP PlatformContacts1,Y
    BEQ ReturnBalanceLoad
    TXA
    CMP PlatformContacts1,X
    RTS
OnlySecondActorIsSmall:
    SEC
OpposedBalance:
    LDA #$01
ReturnBalanceLoad:
    RTS

CompareBalanceForms:
    LDA ActorForms
    BEQ @compare
    LDA ActorForms+1
    BEQ OnlySecondActorIsSmall
    LDA #$00
    RTS
@compare:
    CMP ActorForms+1
    RTS
.if $ != $D6EA
    .error "Balance contact adapters exceed their mapper span"
.endif

.pad $D715,$FF

SyncPlatformPassengers:
    JMP SyncPassengers

MovePairedPlatform:
    LDA #$0E
    JSR AcceleratePlatform
    JSR LimitPlatformMotion
    LDY #$01
    JSR CarryPassenger
    LDY #$00
CarryPassenger:
    JSR RequirePassenger
ApplyPassengerMotion:
    LDA ActorX,Y
    CLC
    ADC PlatformDx
    STA ActorX,Y
    LDA ActorPage,Y
    BIT PlatformDx
    BMI @negative
    ADC #$00
    JMP @store
@negative:
    SBC #$00
@store:
    STA ActorPage,Y
    LDA PlatformDx
    STA ActorCarryDx,Y
    JMP PlacePassenger

CarryHorizontalPassengers:
    JSR MovePlatform
    STA PlatformDx
    LDY #$01
    JSR CarryHorizontalPassenger
    LDY #$00
CarryHorizontalPassenger:
    JSR RequirePassenger
    LDA #$10
    STA PlatformState,X
    BNE ApplyPassengerMotion

DropPairedPlatform:
    JSR AdvancePlatformGravity
    JMP SyncPlatformPassengers

ApplyPassengerGravity:
    LDA PlatformContacts0,X
    BPL @fall
    LDA PlatformContacts1,X
    BMI PlatformDone
@fall:
    JSR ApplyPlatformGravity
    JMP SyncPassengers

RequirePassenger:
    TYA
    BEQ RequireFirstPassenger
    LDA PlatformContacts1,X
    BMI SkipPassenger
PlatformDone:
    RTS
RequireFirstPassenger:
    LDA PlatformContacts0,X
    BMI SkipPassenger
    RTS
SkipPassenger:
    ; Discard the inner return address so the unattached actor is skipped.
    PLA
    PLA
    RTS
.if $ != $D789
    .error "Platform passenger adapters exceed their mapper span"
.endif

.pad $D7F6,$FF
    JMP $CA1A
    RTS

.pad $D8E2,$FF
ReverseObstacleLatch = $06BE
ObstacleSpeed = $4D
ObstacleRenderSlots = $FDEC
ProbeAlternatingObstacle:
    LDA PairMotionFrozen
    ORA $03D7
    BNE @done
    LDA $09
    AND #$01
    EOR #$01
    TAY
    STY PairActor
    LDA $075A,Y
    BMI @done
    LDY ObstacleRenderSlots,X
    JSR $E59D
    LDX EnemySlot
    BCC @clear
    LDA ReverseObstacleLatch,X
    BNE @done
    LDA #$01
    STA ReverseObstacleLatch,X
    LDA ObstacleSpeed,X
    EOR #$FF
    CLC
    ADC #$01
    STA ObstacleSpeed,X
    LDX PairActor
    LDA $079A,X
    BNE @done
    JMP InjureActiveActor
@clear:
    LDA #$00
    STA ReverseObstacleLatch,X
@done:
    RTS
.if $ != $D924
    .error "Alternating obstacle contact exceeds its mapper span"
.endif

.pad $D930,$FF
    LDY PairActor

.pad $D96D,$FF
EnemyState = $26
EnemyDirection = $1E
EnemyHorizontalSpeed = $3F
EnemyContactLatch = $0480
EnemyHitMask = $03D9
EnemyContactActor = $0157
EnemyTargetActor = $0392
EnemyReboundTimer = $0790
ActorDamageTimer = $0798
ActorStarTimer = $079A
ActorStompChain = $047C
ActorStompTimer = $078A
FloateyCode = $0110
FloateyTimer = $012C
FloateyX = $0117
FloateyY = $011E
EnemyRelativeX = $03AE

QueueExtraLifeFloatey:
    LDA #$0B
    STA FloateyCode,X
    RTS
StationaryShellSpeeds:
    .db $30,$D0
StompReboundSpeeds:
    .db $08,$F8

ProbeAlternatingEnemyContact:
    LDA $09
    AND #$01
    TAY
    LDA $075A,Y
    BMI EnemyContactDone
    JSR RejectOffscreenPassenger
    BCS EnemyContactDone
    LDA EnemyHitMask,X
    BNE EnemyContactDone
    LDA PairActorState,Y
    CMP #$08
    BNE EnemyContactDone
    LDA EnemyState,X
    AND #$20
    BNE EnemyContactDone
    STY PairActor
    JSR SelectPlatformRenderSlot
    STY ProbeBoxSegment
    JSR $E59D
    LDX EnemySlot
    BCS ResolveEnemyContact

    LDY PairActor
    LDA ActorDamageTimer,Y
    BNE @keep_latch
    LDX EnemyTouchBoxOffsets,Y
    LDY ProbeBoxSegment
    JSR $E5A3
    LDX EnemySlot
@keep_latch:
    BCS EnemyContactDone
    LDA EnemyContactLatch,X
    AND #$FE
    STA EnemyContactLatch,X
EnemyContactDone:
    RTS

ResolveEnemyContact:
    LDA PairActor
    STA EnemyContactActor,X
    LDY EnemyKind,X
    CPY #$2E
    BNE CheckStarContact
    JMP $D924
CheckStarContact:
    TAY
    LDA ActorStarTimer,Y
    BEQ SetEnemyContactLatch
    JMP $D8B3
EnemyTouchBoxOffsets:
    .db $04,$00
ShellKickFloatey:
    .db $0A,$06,$04
EnemyHazardInjury:
    JMP InjureActiveActor

SetEnemyContactLatch:
    LDY EnemyKind,X
    LDA EnemyContactLatch,X
    AND #$01
    ORA EnemyHitMask,X
    BNE IgnoreEnemyContact
    LDA #$01
    ORA EnemyContactLatch,X
    STA EnemyContactLatch,X
    CPY #$12
    BEQ CheckStompApproach
    CPY #$0D
    BEQ EnemyHazardInjury
    CPY #$0C
    BEQ EnemyHazardInjury
    CPY #$33
    BEQ CheckStompApproach
    CPY #$15
    BCS InjureActiveActor
    LDA $0A
    BEQ InjureActiveActor
    LDA EnemyState,X
    BMI CheckStompApproach
    AND #$07
    CMP #$02
    BCC CheckStompApproach
    LDA EnemyKind,X
    CMP #$06
    BEQ IgnoreEnemyContact

KickStationaryShell:
    LDA #$08
    STA $FF
    LDA EnemyState,X
    ORA #$80
    STA EnemyState,X
    JSR SetEnemyReboundDirection
    LDA StationaryShellSpeeds,Y
    STA EnemyHorizontalSpeed,X
    LDY PairActor
    LDA #$03
    CLC
    ADC ActorStompChain,Y
    LDY EnemyReboundTimer,X
    CPY #$03
    BCS @award
    LDA ShellKickFloatey,Y
@award:
    JMP QueueEnemyFloatey
IgnoreEnemyContact:
    RTS

CheckStompApproach:
    LDY PairActor
    LDA PlayerVerticalSpeed,Y
    BMI @check_height
    BNE StompEnemy
@check_height:
    LDA EnemyKind,X
    CMP #$07
    BCC @timer
    LDA PlayerY,Y
    CLC
    ADC #$0C
    CMP PlatformY,X
    BCC StompEnemy
@timer:
    LDA ActorStompTimer,Y
    BNE StompEnemy
    LDA ActorDamageTimer,Y
    BNE RestoreContactEnemySlot
    LDY EnemyContactActor,X
    LDA ActorX,Y
    SEC
    SBC $071C
    CMP EnemyRelativeX
    BCC @approach_left
    JMP CheckReboundDirection
@approach_left:
    LDA EnemyDirection,X
    CMP #$01
    BNE InjureActiveActor
    JMP TurnEnemyAndInjure

InjureActiveActor:
    LDX PairActor
    LDA ActorDamageTimer,X
    BNE RestoreContactEnemySlot
ContactInjuryAfterTimer:
    LDA ActorForms,X
    BEQ DefeatSmallActor
    LDA #$00
    STA ActorForms,X
    LDA #$08
    STA ActorDamageTimer,X
    ASL A
    STA $FF
    JSR $8450
    LDA #$0A
StartActorInjury:
    LDY #$01
ApplyActorInjury:
    LDX PairActor
    STA PairActorState,X
    STY TerrainFloatState,X
FreezePairMotion:
    LDY #$FF
    STY PairMotionFrozen
    INY
    STY $076A
RestoreContactEnemySlot:
    LDX EnemySlot
    RTS
DefeatSmallActor:
    LDA #$01
    STA $FC
    LDX PairActor
    LSR A
    STA $3D,X
    LDA #$FC
    STA PlayerVerticalSpeed,X
    LDA #$0B
    BNE StartActorInjury

SpecialStompFloatey:
    .db 2,6,5,6
StompEnemy:
    LDA EnemyKind,X
    CMP #$12
    BEQ InjureActiveActor
    LDA #$04
    STA $FF
    LDA EnemyKind,X
    LDY #$00
    CMP #$14
    BEQ @special
    CMP #$08
    BEQ @special
    CMP #$33
    BEQ @special
    CMP #$0C
    BEQ @special
    INY
    CMP #$05
    BEQ @special
    INY
    CMP #$11
    BEQ @special
    INY
    CMP #$07
    BNE ClearWingedEnemy
@special:
    LDA SpecialStompFloatey,Y
    JSR QueueEnemyFloatey
    LDA EnemyDirection,X
    PHA
    JSR $E2A4
    PLA
    STA EnemyDirection,X
    LDA #$20
    STA EnemyState,X
    JSR $C3B1
    STA EnemyHorizontalSpeed,X
    STX ProbeBoxPlatform
    LDX PairActor
    LDA #$FD
    STA PlayerVerticalSpeed,X
    LDX ProbeBoxPlatform
    RTS

ClearWingedEnemy:
    CMP #$09
    BCC StompOrdinaryEnemy
    AND #$01
    STA EnemyKind,X
    LDY #$00
    STY EnemyState,X
    LDA #$03
    JSR QueueEnemyFloatey
    JSR $C3B1
    JSR SetEnemyReboundDirection
    LDA StompReboundSpeeds,Y
    STA EnemyHorizontalSpeed,X
    BNE BounceActorAfterStomp
StompReboundDelay:
    .db $10,$0B
StompOrdinaryEnemy:
    LDA #$04
    STA EnemyState,X
    LDY PairActor
    LDA ActorStompChain,Y
    CLC
    ADC #$01
    STA ActorStompChain,Y
    CLC
    ADC ActorStompTimer,Y
    JSR QueueEnemyFloatey
    LDA ActorStompTimer,Y
    CLC
    ADC #$01
    STA ActorStompTimer,Y
    LDY $0764
    LDA StompReboundDelay,Y
    STA EnemyReboundTimer,X
BounceActorAfterStomp:
    STX ProbeBoxPlatform
    LDX PairActor
    LDA #$FC
    STA PlayerVerticalSpeed,X
    LDX ProbeBoxPlatform
    RTS
CheckReboundDirection:
    LDA EnemyDirection,X
    CMP #$01
    BNE TurnEnemyAndInjure
    JMP InjureActiveActor
TurnEnemyAndInjure:
    JSR $DC95
    JMP InjureActiveActor

SetEnemyReboundDirection:
    LDA EnemyContactActor,X
    STA EnemyTargetActor,X
    JSR $E3B2
    BPL @direction
    INY
@direction:
    STY EnemyDirection,X
    DEY
    RTS

QueueEnemyFloatey:
    STA FloateyCode,X
    LDA #$30
    STA FloateyTimer,X
    LDA PlatformY,X
    STA FloateyY,X
    LDA EnemyRelativeX
    STA FloateyX,X
    RTS
.if $ != $DB9D
    .error "Enemy contact adapters exceed their mapper span"
.endif

.pad $DBE8,$FF
    LDA PlatformRenderSlot,X

.pad $DC40,$FF
    BPL $DC4C

.pad $DC72,$FF
    LDA $0157,Y
    STA $0157,X

.pad $DCB6,$FF
DetectPlatformPassengers:
    JSR $C9E0
    LDA PairMotionFrozen
    BNE EndPassengerProbe
    LDY #$01
    JSR ProbePlatformPassenger
    LDY #$00
ProbePlatformPassenger:
    LDA $075A,Y
    BMI EndPassengerProbe
    STY PairActor
    LDA EnemyKind,X
    CMP #$24
    BNE ProbeCurrentPlatform
    LDA LinkedPlatform,X
    BPL @probe_linked
    LDA $0461
    BNE ProbeCurrentPlatform
    RTS
@probe_linked:
    TAX
    JSR ProbeCurrentPlatform
    LDY PairActor

ProbeCurrentPlatform:
    JSR RejectOffscreenPassenger
    BCS EndPassengerProbe
    JSR SelectPlatformRenderSlot
    LDA PlatformY,X
    STA PlatformDx
    TXA
    PHA
    STY $06
    JSR $E59D
    PLA
    TAX
    BCC EndPassengerProbe
    LDY $06
    JSR $DD48
EndPassengerProbe:
    LDX EnemySlot
    RTS
.if $ != $DD00
    .error "Passenger probes exceed their mapper span"
.endif

DetectSegmentedPlatform:
    LDA PairMotionFrozen
    BNE @done
    LDY PairActor
    BEQ @onscreen
    JSR $C9E2
@onscreen:
    JSR RejectOffscreenPassenger
    BCS @done
    LDA #$02
    STA PlatformDx
@segment:
    LDX EnemySlot
    JSR SelectPlatformRenderSlot
    AND #$02
    BNE @done
    LDA ProbeBoxTop,Y
    CMP #$20
    BCC @advance
    STY ProbeBoxSegment
    JSR $E59D
    LDY ProbeBoxSegment
    BCS AttachPassengerToSegment
@advance:
    LDA ProbeBoxTop,Y
    CLC
    ADC #$80
    STA ProbeBoxTop,Y
    LDA ProbeBoxBottom,Y
    CLC
    ADC #$80
    STA ProbeBoxBottom,Y
    DEC PlatformDx
    BNE @segment
@done:
    LDX EnemySlot
    RTS

AttachPassengerToSegment:
    LDX EnemySlot
AttachPassenger:
    STX ProbeBoxPlatform
    LDX PairActor
    BEQ @box
    LDX #$04
@box:
    STX ProbeBoxActor
    LDA ProbeBoxBottom,Y
    SEC
    SBC ProbeBoxTop,X
    CMP #$04
    BCS @top
    LDX PairActor
    LDA PlayerVerticalSpeed,X
    BPL @top
    LDA #$01
    STA PlayerVerticalSpeed,X
@top:
    LDX ProbeBoxActor
    LDA ProbeBoxBottom,X
    SEC
    SBC ProbeBoxTop,Y
    CMP #$06
    BCS @sides
    LDX PairActor
    LDA PlayerVerticalSpeed,X
    BMI @sides
    LDA PlatformDx
    LDX ProbeBoxPlatform
    LDY EnemyKind,X
    CPY #$2B
    BEQ @record
    CPY #$2C
    BEQ @record
    TXA
@record:
    LDX EnemySlot
    LDY PairActor
    BEQ @record_first
    STA PlatformContacts1,X
    BNE @reset_float
@record_first:
    STA PlatformContacts0,X
@reset_float:
    LDA #$00
    STA $0024,Y
    RTS
@sides:
    LDX ProbeBoxActor
    LDA #$01
    STA PlatformDx
    LDA ProbeBoxRight,X
    SEC
    SBC ProbeBoxLeft,Y
    CMP #$08
    BCC @push
    INC PlatformDx
    LDA ProbeBoxRight,Y
    CLC
    SBC ProbeBoxLeft,X
    CMP #$09
    BCS @finish
@push:
    JSR $E1B2
@finish:
    LDX EnemySlot
    RTS
.if $ != $DDC1
    .error "Platform contact adapters exceed their mapper span"
.endif

; The first offset occupies the preceding routine's RTS.
PassengerSurfaceOffsets = $DDC0
    .db $80,$00
PlaceOffsetPassenger:
    LDA PlatformY,X
    CLC
    ADC PassengerSurfaceOffsets,Y
    LDY PairActor
    JMP PlacePassengerAtY

PlacePlatformPair:
    LDY #$01
    JSR PlaceAttachedPassenger
    LDY #$00
PlaceAttachedPassenger:
    JSR RequirePassenger
PlacePassengerFromPlatform:
    LDA PlatformY,X
PlacePassengerAtY:
    STA $0E
    LDA PlatformYPage,X
    CMP #$01
    BNE PassengerPlacementDone
    LDA PairActorState,Y
    CMP #$0B
    BEQ PassengerPlacementDone
    LDA $0E
    SEC
    SBC #$20
    STA PlayerY,Y
    LDA PlatformYPage,X
    SBC #$00
    STA PlayerYPage,Y
    LDA #$00
    STA PlayerVerticalSpeed,Y
    STA PlayerYFraction,Y
PassengerPlacementDone:
    RTS

RejectOffscreenPassenger:
    LDA RelativePlayerX,Y
    CMP #$F0
    BCS @done
    LDA PlayerYPage,Y
    SBC #$00
    BNE @done
    LDA PlayerY,Y
    CMP #$D0
@done:
    RTS

SelectPlatformRenderSlot:
    LDY PlatformRenderSlot,X
    LDA RenderPlatformFlags
    AND #$0F
    CMP #$0F
    RTS
.if $ != $DE20
    .error "Passenger placement exceeds its mapper span"
.endif

TerrainYLimit:
    .db $10,$20,$20
TerrainProbeIndex = $EB
TerrainBlockOffset = $04
TerrainQuadSolidLimit = $E208
TerrainHeadProbe = $E64D
TerrainFeetProbe = $E64C
TerrainSideProbe = $E650
TerrainCollectCoin = $E00F
TerrainCheckCoin = $E213
TerrainResolveHidden = $E0F6
TerrainClassifySide = $E20C
TerrainFlagpoleContact = $E04B
TerrainImpedeMotion = $E1B2
TerrainCheckSpring = $E116
TerrainVerticalPipe = $E127
TerrainAxeContact = $E018
TerrainProbeRows = $E611
TerrainPlayerDirection = $1C
TerrainChangeSize = $045B
TerrainCrouch = $014F
TerrainActorMask = $047E
TerrainActorHigh = $A7
TerrainActorLow = $C3
TerrainActorX = $8B
TerrainHorizontalPipeState = $03C3
TerrainHorizontalPipeTimer = $06DB
TerrainHorizontalPipeProfile = $B199
TerrainPpuX = $03AD

ProbeNativeActorTerrain:
    LDX PairActor
    LDA $0716
    BNE TerrainHeadDone
    LDA PairActorState,X
    CMP #$0B
    BEQ TerrainHeadDone
    CMP #$04
    BCC TerrainHeadDone
    LDA #$01
    LDY TerrainCrouch,X
    BNE @set_float
    LDA TerrainFloatState,X
    BEQ @fall
    CMP #$03
    BNE @check_page
@fall:
    LDA #$02
@set_float:
    STA TerrainFloatState,X
@check_page:
    LDA TerrainActorHigh,X
    CMP #$01
    BNE TerrainHeadDone
    LDA #$FF
    STA TerrainActorMask,X
    LDA TerrainActorLow,X
    CMP #$CF
    BCC SelectTerrainProbeRows
TerrainHeadDone:
    RTS

SelectTerrainProbeRows:
    LDY #$02
    LDA TerrainChangeSize,X
    BNE @row
    LDA ActorForms,X
    BEQ @row
    DEY
    LDA TerrainCrouch,X
    BNE @row
    DEY
@row:
    LDA TerrainProbeRows,Y
    STA TerrainProbeIndex
    LDY PairActor
    LDX ActorForms,Y
    LDA TerrainChangeSize,Y
    BEQ @head
    LDX #$00
@head:
    LDA PlayerY,Y
    CMP TerrainYLimit,X
    BCC ProbeNativeActorFeet
    LDY TerrainProbeIndex
    JSR TerrainHeadProbe
    BEQ ProbeNativeActorFeet
    JSR TerrainCheckCoin
    BCS CommitTerrainCoin
    LDX PairActor
    LDY PlayerVerticalSpeed,X
    BPL ProbeNativeActorFeet
    LDY TerrainBlockOffset
    CPY #$04
    BCC ProbeNativeActorFeet
    JSR $E201
    LDX PairActor
    PHA
    LDA $02
    STA $015D,X
    LDA $06
    STA $015F,X
    LDA $07
    STA $0161,X
    STX $06CE
    PLA
    BCS @bump
    LDY $0A
    BEQ @stop
    LDY $0778,X
    BNE @stop
    JSR $BCBD
    JMP ProbeNativeActorFeet
@bump:
    CMP #$26
    BEQ @stop
    LDA #$02
    STA $FF
@stop:
    LDA #$01
    STA PlayerVerticalSpeed,X

ProbeNativeActorFeet:
    LDY TerrainProbeIndex
    LDX PairActor
    LDA TerrainActorLow,X
    CMP #$CF
    BCS StartNativeSideProbe
    JSR TerrainFeetProbe
    JSR TerrainCheckCoin
    BCS CommitTerrainCoin
    PHA
    JSR TerrainFeetProbe
    STA PlatformDx
    PLA
    STA $01
    BNE InterpretNativeFloor
    LDA PlatformDx
    BEQ StartNativeSideProbe
    JSR TerrainCheckCoin
    BCC InterpretNativeFloor
CommitTerrainCoin:
    JMP TerrainCollectCoin

InterpretNativeFloor:
    JSR $E222
    CMP #$24
    BNE @solid
    JMP TerrainFlagpoleContact
@solid:
    CMP TerrainQuadSolidLimit,X
    BCS StartNativeSideProbe
    LDX PairActor
    LDY PlayerVerticalSpeed,X
    BMI StartNativeSideProbe
    CMP #$C5
    BNE @not_axe
    JMP TerrainAxeContact
@not_axe:
    JSR TerrainResolveHidden
    BEQ StartNativeSideProbe
    LDY $070D,X
    BNE ClearNativeFloat
    LDY TerrainBlockOffset
    CPY #$05
    BCC @land
    LDA TerrainPlayerDirection,X
    STA PlatformDx
    JMP TerrainImpedeMotion
@land:
    JSR $E0FD
    LDA #$F0
    AND TerrainActorLow,X
    STA TerrainActorLow,X
    JSR TerrainVerticalPipe
    LDX PairActor
    LDA #$00
    STA PlayerVerticalSpeed,X
    STA PlayerYFraction,X
    STA $047C,X
ClearNativeFloat:
    LDA #$00
    STA TerrainFloatState,X

StartNativeSideProbe:
    LDY TerrainProbeIndex
    INY
    INY
    LDA #$02
    STA PlatformDx
AdvanceNativeSideProbe:
    INY
    STY TerrainProbeIndex
    LDX PairActor
    LDA TerrainActorLow,X
    CMP #$20
    BCC ProbeNativeLowerSide
    CMP #$E4
    BCS NativeSideDone
    JSR TerrainSideProbe
    BEQ ProbeNativeLowerSide
    CMP #$C5
    BNE @skip_upper
    LDY $0461
    BNE ProbeNativeLowerSide
@skip_upper:
    CMP #$1C
    BEQ ProbeNativeLowerSide
    CMP #$6B
    BEQ ProbeNativeLowerSide
    JSR TerrainClassifySide
    BCC HandleNativeSide

ProbeNativeLowerSide:
    LDY TerrainProbeIndex
    INY
    LDX PairActor
    LDA TerrainActorLow,X
    CMP #$08
    BCC NativeSideDone
    CMP #$D0
    BCS NativeSideDone
    JSR TerrainSideProbe
    BNE CheckNativeSideAxe
    DEC PlatformDx
    BNE AdvanceNativeSideProbe
NativeSideDone:
    RTS
CheckNativeSideAxe:
    CMP #$C5
    BNE HandleNativeSide
    LDY $0461
    BNE NativeSideDone
HandleNativeSide:
    JSR TerrainResolveHidden
    BEQ NativeSideDone
    JSR TerrainClassifySide
    BCC @coin
    JMP TerrainFlagpoleContact
@coin:
    JSR TerrainCheckCoin
    BCS TerrainCollectCoin
    JSR TerrainCheckSpring
    BCC CheckHorizontalPipeContact
    LDX PairActor
    LDA $070D,X
    BNE NativeSideDone
PushNativeSide:
    JMP TerrainImpedeMotion

CheckHorizontalPipeContact:
    LDX PairActor
    LDY TerrainFloatState,X
    BNE PushNativeSide
    LDY $013A,X
    DEY
    BNE PushNativeSide
    CMP #$6C
    BEQ @pipe
    CMP #$1F
    BNE PushNativeSide
@pipe:
    LDA TerrainPpuX
    CMP #$E0
    BCS PushNativeSide
    LDA TerrainHorizontalPipeState,X
    CMP #$03
    BCS @set_pipe
    LDY #$10
    STY $FF
@set_pipe:
    ORA TerrainHorizontalPipeProfile,X
    STA TerrainHorizontalPipeState,X
    LDA TerrainActorX,X
    AND #$0F
    BEQ @actor_state
    LDY #$00
    LDA $071A
    BEQ @pipe_timer
    INY
@pipe_timer:
    LDA $E00D,Y
    STA TerrainHorizontalPipeTimer
@actor_state:
    LDA PairActorState,X
.if $ != $E000
    .error "Native terrain adapters exceed their mapper span"
.endif
