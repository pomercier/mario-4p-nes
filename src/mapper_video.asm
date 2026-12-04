; Banked screen task adapters, packet writers and decoder.
.org $8015
CastleMessage = $8BC9
CastleMessageEnd = $827A
PlayerLives = $075A
ScreenTask = $073C
VideoPacket = $0301
AdvanceVictoryActor = $AF4F
SkipVictoryActor = $8236
ActiveActor = $EE
VictoryPage = $013C
VictoryPending = $013D
PlayerMode = $076F
BlankTile = $24
Mode = $E2
ModeTask = $E3
World = $E4

BeginSpriteClear:
    LDY #$00

.pad $802E,$FF
EndSpriteClear:
    RTS
RunTitleTask:
    LDA ModeTask

.pad $8042,$FF

PrepareTitleParty:
    LDY #$02
    LDA PlayerMode
    BNE @second_slot
    LDY #BlankTile
    JSR $F0CF
    LDY #$FF
@second_slot:
    STY PlayerLives+1
    LDY #$00
    LDA $06F6
    CMP #$10
    BEQ $8060
    CMP #$90
    BNE $8063
.if $ != $8060
    .error "Title party preparation exceeds its mapper span"
.endif

.pad $8099,$FF
    JMP CycleTitleParty

.pad $80C5,$FF
ClearMenuInputs:
    LDA #$00
    STA $E0
    STA $06F6
    STA $E1
    STA $06F7
.if $ != $80D1
    .error "Menu input reset exceeds its mapper span"
.endif

.pad $80EC,$FF
    BPL $80F4

.pad $8117,$FF
SelectWorld:
    STA World
    LDX #$00
    STX $0761
    RTS

.pad $8127,$FF
WriteMenuCursor:
    LDY #$08
@packet:
    LDA CursorPacket,Y
    STA $0300,Y
    DEY
    BPL @packet
    LDX PlayerMode
    LDA #$CE
    STA $0304,X
    RTS

CursorPacket:
    ; Four vertical entries starting at nametable address $2249.
    .db 8, $22, $49, $84, BlankTile, BlankTile, BlankTile, BlankTile, 0
    NOP
.if $ != $8145
    .error "Menu cursor writer exceeds its mapper span"
.endif

.pad $8159,$FF
; Slot 1's opening controller schedule in the legacy attract path.
DemoPartnerOpening:
    .db 1, 1, 1, $C1, 1, 1, 1, 1

.pad $8170,$FF
DemoOpeningDelays:
    .db 11, 144, 8, 8

.pad $81AC,$FF
RunVictoryTask:
    JSR SelectVictoryTask
    LDA ModeTask
    BEQ @draw
    LDX #$00
    STX $0B
    STX $E0
    STX $E1
    JSR $C06E
@draw:
    JSR $F0D9
    JMP $ADAF
SelectVictoryTask:
    LDA ModeTask
.if $ != $81C6
    .error "Victory task adapter exceeds its mapper span"
.endif

.pad $81E1,$FF

VictoryTargetX:
    .db $58, $40

WalkVictoryActor:
    LDA PlayerLives,X
    BMI SkipVictoryActor
    STX ActiveActor
    LDY #$00
    STY VictoryPending
    STY $0719
    LDA $6F,X
    CMP VictoryPage
    BNE @walk
    LDA $8B,X
    CMP VictoryTargetX,X
    BCS @advance
@walk:
    INC VictoryPending
    INY
@advance:
    TYA
    JMP AdvanceVictoryActor

WalkNativeVictoryPair:
    LDX #$01
    JSR WalkVictoryActor
    LDX #$00
    ; The caller for the final actor is linked by the engine.
.if $ != $820F
    .error "Victory walk exceeds its mapper span"
.endif

.pad $8259,$FF
    BEQ CopyCastleMessage

.pad $8297,$FF

CopyCastleMessage:
    STY $0768
@message:
    LDA CastleMessage,Y
    STA VideoPacket,Y
    INY
    CPY #$0D
    BNE @message

    ; Pick the name for the participating player slots.
    LDX #$0D
    LDA PlayerLives
    BMI @name
    LDX #$14
    LDA PlayerLives+1
    BMI @name
    LDX #$1B
@name:
    LDA CastleMessage,X
    STA VideoPacket,Y
    INX
    INY
    CPY #$15
    BNE @name
    BEQ CastleMessageEnd
.if $ != $82C3
    .error "Castle message writer exceeds its mapper span"
.endif

.pad $82F7,$FF
    STA PlayerLives+1
    JMP $9063

.pad $832B,$FF
    STA ActiveActor

.pad $8340,$FF
    NOP
    LDX ActiveActor

.pad $835A,$FF
    JMP $BBF3
    JSR AllocateTwoSprites

    ; Continue with the shared OAM allocation entries.
.pad $839C,$FF
AllocateFourSprites:
    LDA #$10
    BNE AllocateOam
AllocateTwoSprites:
    LDA #$08
    BNE AllocateOam
AllocateOneSprite:
    LDA #$04
AllocateOam:
    STA $EB
    LDY $074D
    LDA $06DC
    BMI AllocateOamDown
AllocateOamUp:
    TYA
    CLC
    ADC $EB
    BCS @wrap
    STA $074D
    RTS
@wrap:
    LDY #$C0
    BNE AllocateOamUp
AllocateOamDown:
    TYA
    SEC
    SBC $EB
    CMP #$84
    BCC @wrap
    TAY
    STY $074D
    RTS
@wrap:
    LDY #$9C
    BNE AllocateOamDown
RunScreenTask:
    LDA ScreenTask
.if $ != $83D2
    .error "Sprite allocation exceeds its mapper span"
.endif

.pad $83FF,$FF
    BNE $842A

.pad $841B,$FF
    JSR $F586
    JMP $856C

.pad $843C,$FF
; Regular and fire fallback triplets in NES palette order.
LegacyActorColors:
    .db $18,$16,$27
    .db $06,$37,$27

.pad $846D,$FF
    LDX $0300

.pad $84B0,$FF
WritePairHud:
    LDY #$00
    JSR $BBFD
    LDY #$01
    JSR $BBFD

.pad $84EF,$FF
ResumeScreenAfterDeath:
    LDA $0759
    BEQ @next_task
    LDA #$00
    STA $0759
    LDA #$02
    BNE $8522
@next_task:
    INC ScreenTask
    JMP $856C
    LDX ActiveActor
.if $ != $8505
    .error "Screen task exceeds its mapper span"
.endif

.pad $8578,$FF
ScreenPackets:
    .db $20,$41,12,$16,$28,BlankTile,BlankTile,BlankTile,BlankTile,BlankTile,0,BlankTile,BlankTile,$2E,$29
.pad $8595,$FF
    .db $20,$61,12,$15,$28,BlankTile,BlankTile,BlankTile,BlankTile,BlankTile

.pad $85CB,$FF
    .db $22,$4D

.pad $8635,$FF
    .db BlankTile,BlankTile,BlankTile,BlankTile,BlankTile

.pad $8648,$FF
ScreenPacketOffsets:
    .db $85AD-ScreenPackets,$85AD-ScreenPackets
    .db $85D6-ScreenPackets,$85DE-ScreenPackets
    .db $85E9-ScreenPackets,$85E9-ScreenPackets
    .db $85FE-ScreenPackets,$85FE-ScreenPackets
; Select the final character of each five-tile name or the blank entry.
StatusNameEnds:
    .db 9,4,14
QueueScreenLabel:
    PHA
    ASL A
    TAY
    CPY #$06

.pad $8691,$FF
WritePlayerLives:
    STY $0316
    LDY #$07
    JSR WriteLivesDigits
    LDA PlayerMode
    BEQ HideSecondLives
    INX
    LDY #$25

WriteLivesDigits:
    LDA PlayerLives,X
    CLC
    ADC #$01
    CMP #$0A
    BCC @ones
    SBC #$0A
    PHA
    LDA #$9F
    STA $0301,Y
    PLA
@ones:
    STA $0302,Y
    RTS

HideSecondLives:
    LDA #BlankTile
    STA $031D,Y
    RTS
.if $ != $86BE
    .error "Player lives writer exceeds its mapper span"
.endif

CopyPlayerStatus:
    LDA ScreenTask
    CMP #$02
    BEQ @done
    LDX #$02
    LDA $07F8
    ORA $07F9
    ORA $07FA
    BEQ @copy
    LDA PlayerLives
    AND PlayerLives+1
    BMI @copy
    LDX #$01
@actor:
    LDA $0C,X
    CMP #$06
    BEQ @copy
    DEX
    BPL @actor
    RTS
@copy:
    LDA $8650,X
    TAX
    LDY #$04
@label:
    LDA $862B,X
    STA $0304,Y
    DEX
    DEY
    BPL @label
@done:
    RTS
.if $ != $86F7
    .error "Player status writer exceeds its mapper span"
.endif

.pad $8726,$FF
ColumnBankedWorkers:
    .dw $872E,$87CA,$8882,$88AA

.pad $8BE2,$FF
; Continue the castle packet with its mark, terminator and alternate label.
    .db $2B,0,$0D,$1E,$0D,$0E,$1C,$2B

; Decode the length, address direction and repeat bits of each NES VRAM packet.
.pad $8CC8,$FF
    BEQ FinishPacketStream

BeginPacket:
    STA $2006
    INY
    LDA ($00),Y
    STA $2006
    INY
    LDA ($00),Y
    STA $02
    AND #$3F
    TAX
    LDA $076D
    ORA #$04
    BIT $02
    BMI WriteControl
    AND #$FB
WriteControl:
    STA $2000
    BVC ConsecutiveBytes

    INY
    LDA ($00),Y
RepeatByte:
    STA $2007
    DEX
    BNE RepeatByte
    BEQ AdvancePacket

ConsecutiveBytes:
    INY
    LDA ($00),Y
    STA $2007
    DEX
    BNE ConsecutiveBytes

AdvancePacket:
    SEC
    TYA
    ADC $00
    STA $00
    BCC ReadPacket
    INC $01
ReadPacket:
    LDY #$00
    LDA ($00),Y
    BNE BeginPacket

FinishPacketStream:
    STA $2005
    STA $2005
    RTS

SetControl:
    STA $2000
    STA $076D
    RTS
.if $ != $8D1D
    .error "Video decoder exceeds its mapper span"
.endif

RestartAtCheckpoint = $9007
LoadArea = $99D7
EntranceType = $0752
CheckpointPage = $074E

.pad $8D1D,$FF
; Address low byte and width for each native status-number packet.
LegacyNumberPackets:
    .db $F0,6,$43,5,$63,5,$4D,2

.pad $8DBA,$FF
    JMP $8D9B
    LDY #$65

.pad $8DD2,$FF
SaveAreaMode:
    LDX #$04
@save:
    LDA Mode,X
    PHA
    DEX
    BPL @save
    LDY #$4B
.if $ != $8DDC
    .error "Area mode save exceeds its mapper span"
.endif

.pad $8DDF,$FF
RestoreAreaState:
    INX
@restore:
    PLA
    STA Mode,X
    INX
    CPX #$05
    BNE @restore

    LDX #$2C
    LDA #$00
@clear_timers:
    STA $0771,X
    DEX
    BPL @clear_timers

    LDY CheckpointPage
    LDA EntranceType
    ORA EntranceType+1
    BEQ @camera
    LDY $0751
@camera:
    STY $071A
    STY $0725
    STY $0728
    JSR $AE7D
.if $ != $8E0C
    .error "Area restore exceeds its mapper span"
.endif

.pad $8E66,$FF
    LDA #$02
    STA PlayerLives
    LDA #$FF

.pad $8EA4,$FF
    INC $0722

.pad $8EBA,$FF
    CPY #$70

.pad $8ED3,$FF
    LDX ActiveActor

.pad $8EFC,$FF
    .db $40

.pad $8F17,$FF
EntranceX = $8EF8
EntranceActorOffset = $8EFC
EntrancePoseIndex = $8EFE
EntranceY = $8F02
EntranceAttributes = $8F0B

PlaceEnteringActor:
    LDA $071A
    STA $6F,X
    LDA #$28
    STA $0709,X
    LDA #$01
    STA $013A,X
    STA $A7,X

    LDY #$00
    STY $24,X
    DEC $047E,X
    LDA $0462
    BEQ @stance
    STY CheckpointPage
@stance:
    LDA $0A
    BNE @apply_stance
    INY
@apply_stance:
    TYA
    STA $014F,X
    LDY EntranceType,X
    LDX $06F8
    TYA
    BEQ @coordinates
    CPY #$01
    BEQ @coordinates
    LDX EntrancePoseIndex,Y
@coordinates:
    LDA EntranceX,Y
    STA $8B
    LDA EntranceActorOffset,Y
    STA $8C
    LDA EntranceY,X
    STA $C3
    STA $C4
    LDA EntranceAttributes,X
    STA $03C3
    ORA #$01
    STA $03C4
    JSR $8450
    LDX ActiveActor
.if $ != $8F71
    .error "Actor entrance placement exceeds its mapper span"
.endif

.pad $8FB0,$FF
BeginActorDeath:
    LDX ActiveActor
    LDA #$07
    STA $0C,X
    LDA #$00
    STA $E0,X
    RTS
.if $ != $8FBB
    .error "Actor death entry exceeds its mapper span"
.endif

.pad $8FCE,$FF
CycleTitleParty:
    INC PlayerMode
    LDA PlayerMode
    AND #$03
    STA PlayerMode
    JSR WriteMenuCursor
    JMP $80C5
    NOP
.if $ != $8FE0
    .error "Title party selector exceeds its mapper span"
.endif

.pad $8FF0,$FF
; The second extra actor's intermission icon uses four OAM records.
    .db $C8,$C0,$02,$60
    .db $C8,$C1,$02,$68
    .db $D0,$C2,$02,$60
    .db $D0,$C3,$02,$68
    .pad $9007,$EA

.pad $902F,$FF
    JMP ResumeStage
RunGameOverTask:
    LDA ModeTask

.pad $904F,$FF
UpdateGameOver:
    LDA #$00
    STA $0769
    LDA $06F6
    ORA $06F7
    AND #$10
    BNE @check_lives
    LDA $079C
    BNE ReturnFromGameOver
@check_lives:
    LDA PlayerLives
    BPL @continue
    LDA PlayerLives+1
    BPL @continue
    LDA #$80
    STA $FC
    LDA World
    STA $07FD
    LDA #$00
    STA ModeTask
    STA $079C
    STA Mode
    RTS
@continue:
    JMP RestartAtCheckpoint

ResumeStage:
    JSR LoadArea
    LDX ActiveActor
    INC $0757
    LDA #$00
    STA $DF
    STA $E5,X
    STA $0C
    STA $0D
    STA ModeTask
    LDA #$01
    STA Mode
ReturnFromGameOver:
    RTS
.if $ != $909C
    .error "Game over transition exceeds its mapper span"
.endif

.pad $90B0,$FF
    JMP $8982
    RTS


.include "mapper_player.asm"
.include "mapper_enemies.asm"
.include "mapper_platform.asm"
.include "mapper_terrain.asm"
.include "mapper_animation.asm"

.pad $F56F,$FF
LoadTitlePackets = $8D93
FinishScreenTask = $8575
AdvanceTitleTask = $84A2

SkipTitleLoad:
    JMP FinishScreenTask

TitleScreenTask:
    LDA Mode
    BNE SkipTitleLoad
    STA $8000
    JSR LoadTitlePackets
    LDA #$02
    STA $8000
    LDA #$05
    JMP AdvanceTitleTask
.include "mapper_sprite_slots.asm"
