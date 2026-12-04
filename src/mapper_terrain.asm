; Native terrain entries used by the active pair and the resident fallbacks.
.pad $E018,$FF
TerrainPairMode = $0461
TerrainPartnerSlot = $FDDF
TerrainActorX = $8B
TerrainActorPage = $6F
TerrainActorSpeed = $3D
TerrainActorY = $C3
TerrainActorFacing = $013A
TerrainFlagY = $070F
TerrainFlagScore = $010E
TerrainFlagScoreThresholds = $E046

LegacyPairedAxeGate:
    LDA TerrainPairMode
    BEQ $E031
    LDY TerrainPartnerSlot,X
    LDA TerrainActorX,X
    CMP TerrainActorX,Y
    LDA TerrainActorPage,X
    SBC TerrainActorPage,Y
    BCS $E00C
    LDA TerrainActorSpeed,Y
    BMI $E00C
.if $ != $E031
    .error "Paired axe gate exceeds its mapper span"
.endif

.pad $E05E,$FF
StartPairedFlagMove:
    LDX ActiveActor
    LDA PairPlayerState,X
    CMP #5
    BEQ FinishNativeClimbing
    LDA #1
    STA TerrainActorFacing,X
    LDA TerrainPairMode
    BNE @check_pair
    INC $0723
@check_pair:
    LDA PairPlayerState,X
    CMP #4
    BEQ StartFlagDescent
    LDY TerrainPartnerSlot,X
    LDA PairPlayerState,Y
    CMP #4
    BEQ StartFlagDescent
    LDA #$33
    JSR $9504
    LDA #$80
    STA $FC
    LSR A
    STA $0714

    ; Save the contact Y position and select the corresponding flag score.
    LDX ActiveActor
    LDA TerrainActorY,X
    STA TerrainFlagY,X
    LDY #4
@threshold:
    CMP TerrainFlagScoreThresholds,Y
    BCS @score
    DEY
    BNE @threshold
@score:
    TYA
    STA TerrainFlagScore,X
StartFlagDescent:
    LDX ActiveActor
    LDA #4
    STA PairPlayerState,X
    BNE FinishNativeClimbing

CheckNativeVine:
    CMP #$26
    BNE FinishNativeClimbing
    LDX ActiveActor
    LDA TerrainActorY,X
    CMP #$20
    BCS FinishNativeClimbing
    LDA #1
    STA PairPlayerState,X
FinishNativeClimbing:
    LDX ActiveActor
.if $ != $E0BF
    .error "Flag and vine transition exceeds its mapper span"
.endif

.pad $E121,$FF
PortalReady = $039C
PipeTimer = $06DB
PipePartnerState = $B199
HorizontalPairRange = $F4F4
WarpTableSelector = $06D3
WarpWorlds = $863A
WorldAreaIndex = $9A85
WorldFirstArea = $9A8D

ClearPortalReady:
    LDA #$00
SetPortalReady:
    STA PortalReady
    RTS

TryVerticalPipe:
    LDA PairPlayerPad,X
    AND #$04
    BEQ ClearPortalReady
    LDA $00
    CMP #$11
    BNE ClearPortalReady
    LDA $01
    CMP #$10
    BNE ClearPortalReady
    LDY $0461
    BEQ StartPipeEntry

    ; A paired entry requires aligned actors and acknowledgement from slot 1.
    LDA PairPlayerFloat,X
    EOR #$02
    BNE ClearPortalReady
    TAX
    JSR HorizontalPairRange
    BNE ClearPortalReady
    LDA ActiveActor
    BNE SetPortalReady
    LDA PortalReady
    BEQ ClearPortalReady
    INX

StartPipeEntry:
    LDA #$18
    STA PipeTimer
@slot:
    ASL PipeTimer
    LDA #$03
    STA PairPlayerState,X
    LDA PipePartnerState,X
    STA $03C3,X
    TYA
    BEQ @sound
    DEX
    BPL @slot
    INX
@sound:
    LDA #$10
    STA $FF
    LDA WarpTableSelector
    BEQ ClearPortalReady

    ; The selector provides a row of three destinations. Screen X chooses
    ; the left, centre or right pipe within that row.
    AND #$03
    ASL A
    ASL A
    TAY
    LDA $8B,X
    CMP #$60
    BCC @destination
    INY
    CMP #$A0
    BCC @destination
    INY
@destination:
    LDX WarpWorlds,Y
    DEX
    STX World
    LDY WorldAreaIndex,X
    LDA WorldFirstArea,Y
    STA $0750
    LDA #$80
    STA $FC
    LDA #$00
    STA $0751
    STA $0761
    STA $075C
    STA EntranceType
    STA EntranceType+1
    INC $075D
    INC $0757
    RTS
.if $ != $E1B2
    .error "Pipe route exceeds its mapper span"
.endif

ImpededActorMotion:
    LDA #$00
    LDX ActiveActor
    LDY PairPlayerDx,X
    LDX $00
    DEX
    BNE @right
    INX
    CPY #$00
    BMI @mask
    LDA #$FF
    BNE @move
@right:
    LDX #$02
    CPY #$01
    BPL @mask
    LDA #$01
@move:
    STX $0E
    LDX ActiveActor
    PHA
    LDA #$10
    STA $077A,X
    PLA
    LDY #$00
    STY PairPlayerDx,X
    CMP #$00
    BPL @page_delta
    DEY
@page_delta:
    STY $00
    CLC
    ADC $8B,X
    STA $8B,X
    LDA $6F,X
    ADC $00
    STA $6F,X
    LDX $0E
@mask:
    TXA
    LDX ActiveActor
    EOR #$FF
    AND $047E,X
    STA $047E,X
    RTS
.if $ != $E1FD
    .error "Actor side contact exceeds its mapper span"
.endif
