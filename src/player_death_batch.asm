; Bank 3. The native death dispatcher is about to reload the area.
; Register every selected, living actor already doomed or irreversibly
; below the playfield before that reload clears the other actors' tasks.
.org $D500
RecordPlayerDeaths:
.if SETTLE_PENDING_REWARDS
    ; An area restart can erase a confirmed reward before the animation
    ; timer reaches the native award update.
    LDA $076F
    BEQ PendingRewardsRecorded
    LDA $E2
    CMP #$01
    BNE PendingRewardsRecorded
    JSR RecordPendingRewards
PendingRewardsRecorded:
.endif
.if NATIVE_DEATH_TRANSITION
    ; smb.nes $91CD. Silence event precedes the separate area-init cue.
    INC $0769
    LDA #$00
    STA $0722
    LDA #$80
    STA $FC
.endif
    LDX #$01
NativeDeaths:
    LDA $075A,X
    BMI NextNativeDeath
    LDA $0C,X
    CMP #$06
    BEQ RecordNativeDeath
    CMP #$0B
    BEQ RecordNativeDeath
    CMP #$08
    BNE NextNativeDeath
    LDA $A7,X
    CMP #$02
    BMI NextNativeDeath
RecordNativeDeath:
    DEC $075A,X
    LDA #$00
    STA $E5,X
    LDA #$08
    STA $0C,X
NextNativeDeath:
    DEX
    BPL NativeDeaths
    LDA $076F
    CMP #$02
    BCC DeathsRecorded
    AND #$01
    TAX
ExtraDeaths:
    LDA $01AE,X
    BMI NextExtraDeath
    LDA $0170,X
    CMP #$06
    BEQ RecordExtraDeath
    CMP #$0B
    BEQ RecordExtraDeath
    CMP #$08
    BNE NextExtraDeath
    LDA $0180,X
    CMP #$02
    BMI NextExtraDeath
RecordExtraDeath:
    DEC $01AE,X
    LDA #$00
    STA $0184,X
    LDA #$08
    STA $0170,X
NextExtraDeath:
    DEX
    BPL ExtraDeaths
DeathsRecorded:
.if PRESERVE_SOLO_GAME_OVER
    ; The restart bookkeeping uses task 8 for actors returning to play.
    ; The original keeps its terminal task 6 on the solo Game Over screen.
    LDA $076F
    BNE KeepRestartTasks
    LDA $075A
    BPL KeepRestartTasks
    LDA #$06
    STA $0C
KeepRestartTasks:
.endif
.if NATIVE_DEATH_TRANSITION
    ; Native checkpoint table, packed as two levels per byte. It stays in
    ; bank 4 while the life recorder has bank 3 mapped at $C000.
    LDA $E4
    ASL A
    TAX
    LDA $075C
    AND #$02
    BEQ ReadCheckpoint
    INX
ReadCheckpoint:
    LDY $8FBB,X
    LDA $075C
    LSR A
    TYA
    BCS CheckpointNibble
    LSR A
    LSR A
    LSR A
    LSR A
CheckpointNibble:
    AND #$0F
    CMP $071A
    BCC StoreCheckpoint
    BEQ StoreCheckpoint
    LDA #$00
StoreCheckpoint:
    STA $074E
.endif
    RTS

.if SETTLE_PENDING_REWARDS
RecordPendingRewards:
    LDX #$05
PendingRewardSlot:
    LDA $0110,X
    BEQ NextPendingReward
    TAY
    LDA $012C,X
    ; The native dispatcher tests the old timer before awarding at $2B.
    ; A lower timer means the reward was already credited.
    CMP #$2B
    BCC NextPendingReward
    LDA $0157,X
    CMP $076F
    BCC CreditPendingReward
    BNE NextPendingReward
CreditPendingReward:
    TXA
    PHA
    LDA $0157,X
    CPY #$0B
    BCC CreditPendingScore
    TAX
    CMP #$02
    BCS CreditPendingExtraLife
    LDA $075A,X
    BMI PendingRewardDone
    INC $075A,X
.if QUEUE_RECOVERED_LIFE_SOUND
    JMP QueueRecoveredLifeSound
.else
    JMP PendingRewardDone
.endif
CreditPendingExtraLife:
    LDA $01AC,X
    BMI PendingRewardDone
    INC $01AC,X
.if QUEUE_RECOVERED_LIFE_SOUND
QueueRecoveredLifeSound:
    ; The original extra life uses bit 6 of the square-2 queue. Preserve
    ; other pending effects so the native audio dispatcher arbitrates them.
    LDA $FE
    ORA #$40
    STA $FE
.endif
    JMP PendingRewardDone
CreditPendingScore:
    JSR $C840
PendingRewardDone:
    PLA
    TAX
    LDA #$00
    STA $0110,X
NextPendingReward:
    DEX
    BPL PendingRewardSlot
    RTS
.endif
