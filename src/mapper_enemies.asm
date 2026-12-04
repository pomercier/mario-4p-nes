; Native enemy entry adapters and physical actor selection.
EnemyIndex = $0E
EnemyType = $16
EnemyState = $26
EnemySpeed = $3F
EnemyX = $8D
EnemyPage = $71
EnemyDispatch = $C8F9
EnemyActorSelection = $F533
ActorXLow = $8B
ActorXPage = $6F
ActorYOffset = $C3
SpawnDistance = $C4E0

.pad $C070,$FF
DispatchEnemySlot:
    BEQ $C08D
    BMI $C099
    LDA EnemyType,X
    SEC
    SBC #$14
    BPL @indexed
    JMP $C944
@indexed:
    ASL A
    TAY
    LDA EnemyDispatch,Y
    STA $06
    LDA EnemyDispatch+1,Y
    STA $07
    JMP ($0006)
.if $ != $C08D
    .error "Enemy dispatcher exceeds its mapper span"
.endif

.pad $C12D,$FF
CheckLoopActorSlots:
    BMI @second
    LDA ActorYOffset
    CMP $C0BA,Y
    BNE $C166
    LDA PairPlayerFloat
    BNE $C166
@second:
    LDA PlayerLives+1
    BMI $C14A
    LDA ActorYOffset+1
    CMP $C0BA,Y
    BNE $C166
    LDA PairPlayerFloat+1
.if $ != $C148
    .error "Loop actor checks exceed their mapper span"
.endif

.pad $C18A,$FF
    LSR A

.pad $C279,$FF
    BEQ $C2B9

.pad $C359,$FF
SpawnSpeedByDifficulty:
    .db $F8,$F4

.pad $C373,$FF
SpawnDelayByPattern:
    .db $80,$50

.pad $C387,$FF
    BNE $C3AA
    LDA #$00
    BEQ $C366
InitializeTargetedEnemy:
    LDA #$00
    STA EnemySpeed,X
    JSR EnemyActorSelection

.pad $C3D8,$FF
    JSR EnemyActorSelection

.pad $C437,$FF
    STX EnemyIndex
    LDX ActiveActor
    LDA ActorYOffset,X
    LDX EnemyIndex

.pad $C477,$FF
    STX EnemyIndex
    LDX ActiveActor
    LDY PairPlayerDx,X
    LDX EnemyIndex

.pad $C4BD,$FF
    LDY EnemyType,X

.pad $C4D9,$FF
    BCC @spawn
    INC EnemyPage,X
@spawn:
    JMP $C856

.pad $C501,$FF
    STX $07
    BNE $C4AB
    JSR $C394
    JSR EnemyActorSelection
    STA ActiveActor

.pad $C534,$FF
    STX EnemyIndex
    LDX ActiveActor
    LDA #$00
    LDY PairPlayerDx,X
    LDX EnemyIndex
    CPY #$00

.pad $C56B,$FF
    STX EnemyIndex
    LDX ActiveActor
    LDA PairPlayerDx,X
    LDX EnemyIndex
    CMP #$00

.pad $C58E,$FF
PositionSpawnRight:
    STX EnemyIndex
    LDX ActiveActor
    LDA ActorXLow,X
    LDX EnemyIndex
    CLC
    ADC SpawnDistance,Y
    STA EnemyX,X
    LDX ActiveActor
    LDA ActorXPage,X
    ADC #$00
    JMP RestoreSpawnIndex
PositionSpawnLeft:
    STX EnemyIndex
    LDX ActiveActor
    LDA ActorXLow,X
    LDX EnemyIndex
    SEC
    SBC SpawnDistance,Y
    STA EnemyX,X
    LDX ActiveActor
    LDA ActorXPage,X
    SBC #$00
RestoreSpawnIndex:
    LDX EnemyIndex
.if $ != $C5BB
    .error "Enemy spawn coordinates exceed their mapper span"
.endif

.pad $C880,$FF
    JSR $C9E0
    BNE $C8A1
    LDA #$00
    STA EnemySpeed,X
    BEQ $C8A1

.pad $C8CC,$FF
    BNE $C8D7
