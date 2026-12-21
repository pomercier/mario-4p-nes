; Bank 9: cold individual death / respawn service.
; Negative lives temporarily remove an actor from all existing live-actor
; loops. FF means eliminated; 80..FE encode a waiting actor's remaining lives.
PendingCount = $62D1 ; low 7 bits waiting actors; bit 7 music resume pending
RespawnTimers = $62D2
RespawnAttempts = $62D6
RespawnActor = $62DA
SpawnX = $62DB
SpawnPage = $62DC
SpawnY = $62DD
AnchorX = $62DE
AnchorPage = $62DF
AnchorY = $62E0
Candidate = $62E1
FloorRow = $62E2
LocalDeathMusic = $62E3 ; area cue saved for an individual native death

; Entered through a bank-5 bridge. Native commands 1/2 stack A;
; command 3 carries an extra-actor index in X.
LocalDeathDispatch:
    CMP #$04
    BNE @physical
    JMP PrepareCollectiveDeath
@physical:
    CMP #$03
    BNE @native
    JMP PhysicalDeathDispatch
@native:
    CMP #$02
    BEQ @pit
    LDA $0C,X
    CMP #$0B
    BNE @freeze
    JSR CanRespawnLocally
    BCC @collective_freeze
    PLA
    JSR RecordLocalDeath
    LDX $0B
    JMP RestoreRespawnBank
@collective_freeze:
    JSR CancelLocalDeathMusic
@freeze:
    PLA
    LDY #$FF
    STY $DF
    INY
    STY $076A
    LDX $0B
    JMP RestoreRespawnBank
@pit:
    ; Cloud bonus areas ($0743 != 0, timer not expired) exit to the main level
    ; at the bottom of the screen instead of killing the falling actor.
    LDA $0759
    BNE @pit_death
    LDA $0743
    BNE @cloud_pit
@pit_death:
    JSR CanRespawnLocally
    BCC @native_pit
    PLA
    LDX $EE
    JSR RecordLocalDeath
    LDX $EE
    JMP RestoreRespawnBank
@cloud_pit:
    LDY #$04
    STY $07
    ; Keep horizontal scrolling unlocked while another living actor is still
    ; on screen in the cloud bonus area; lock once all living actors have left.
    LDY #$01
@cloud_scroll:
    LDA $075A,Y
    BMI @cloud_scroll_extra
    LDA $00A7,Y
    CMP #$02
    BCC @cloud_no_lock
@cloud_scroll_extra:
    LDA $01AE,Y
    BMI @cloud_scroll_next
    LDA $0180,Y
    CMP #$02
    BCC @cloud_no_lock
@cloud_scroll_next:
    DEY
    BPL @cloud_scroll
    LDA #$01
    STA $0723
@cloud_no_lock:
    PLA
    LDX #$00
    JMP $BE32
@native_pit:
    JSR CancelLocalDeathMusic
    PLA
    LDX #$01
    STX $0723
    LDY #$04
    STY $07
    DEX
    JMP $BE32

CanRespawnLocally:
    ; Native mode describes the highest occupied identity, not party size.
    ; The committed identity mask is authoritative, even in Peach-only mode.
    LDA $7FFE
    BEQ @no
    SEC
    SBC #$01
    AND $7FFE
    BEQ @no
    LDA $E2
    CMP #$01
    BNE @no
    LDA $E3
    CMP #$03
    BNE @no
    LDA $07F8
    ORA $07F9
    ORA $07FA
    BEQ @no
    SEC
    RTS
@no:
    CLC
    RTS

RecordLocalDeath:
    LDA $075A,X
    BMI @done
    JSR QueueLocalDeathSound
    LDA #$00
    STA $E5,X
    STA $E0,X
    STA $3D,X
    STA $56,X
    LDA #$08
    STA $0C,X
    LDA #$03
    STA $A7,X
    LDA #$FF
    STA $03D0,X
    DEC $075A,X
    BMI @eliminated
    LDA $075A,X
    ORA #$80
    STA $075A,X
    TXA
    TAY
    LDA $01C8
    CMP #$44
    BCC RegisterWaiting
    INY
    INY
    JMP RegisterWaiting
@eliminated:
    JMP CheckLocalGameOver
@done:
    RTS

QueueLocalDeathSound:
    ; Native event music $01 is the original death jingle. The previous
    ; square-1 $10 request was the pipe-entry effect, not a death cue.
    LDA LocalDeathMusic
    BEQ @queue
    LDA $07B1
    CMP #$01
    BNE @queue
    ; Coincident deaths share the already playing jingle. The native
    ; injury path may have queued $01 again; do not reset its melody.
    LDA $FC
    CMP #$01
    BNE @done
    LDA #$00
    STA $FC
    RTS
@queue:
    ; Save the real active area cue, including a time-warning interruption.
    LDA $F4
    BNE @save_area
    LDA LocalDeathMusic
    BNE @save_area
    LDA $07C5
@save_area:
    STA LocalDeathMusic
    LDA PendingCount
    ORA #$80
    STA PendingCount
    LDA #$01
    STA $FC
@done:
    RTS

RegisterWaiting:
    LDA #$04
    STA RespawnTimers,Y
    LDA #$00
    STA RespawnAttempts,Y
    INC PendingCount
    RTS
CheckLocalGameOver:
    LDA PendingCount
    AND #$7F
    BNE @done
    LDA $075A
    AND $075B
    AND $01AE
    AND $01AF
    BPL @done
    LDA #$03
    STA $E2
    LDA #$00
    STA $E3
    JSR CancelLocalDeathMusic
    LDA #$80
    STA $FC
@done:
    RTS


; Bank-1 enemy contact on the extra actor pair does not call native DAA7.
PhysicalDeathDispatch:
    JSR CanRespawnLocally
    BCC @native
    LDA $01AE,X
    BMI @return
    JSR QueueLocalDeathSound
    LDA #$00
    STA $0184,X
    STA $0178,X
    STA $017A,X
    LDA #$08
    STA $0170,X
    LDA #$03
    STA $0180,X
    LDA #$FF
    STA $019C,X
    DEC $01AE,X
    BMI @eliminated
    LDA $01AE,X
    ORA #$80
    STA $01AE,X
    TXA
    TAY
    INY
    INY
    JSR RegisterWaiting
    JMP @return
@eliminated:
    JSR CheckLocalGameOver
    JMP @return
@native:
    JSR CancelLocalDeathMusic
    LDA #$01
    STA $FC
    LDA #$00
    STA $0178,X
    LDA #$FC
    STA $017A,X
    LDA #$0B
    STA $0170,X
    LDA #$01
    STA $0176,X
    LDA #$FF
    STA $DF
    LDA #$00
    STA $076A
@return:
    TXA
    TAY
    LDX $0B
    LDA #$01
    JMP $F2A5

CancelLocalDeathMusic:
    LDA PendingCount
    AND #$7F
    STA PendingCount
    LDA #$00
    STA LocalDeathMusic
    RTS

; The untouched native sound engine plays event $01. Its natural end
; clears $07B1 and $F4. Resume the retained area cue once, through $FB.
; If a new area/event has already taken over, never override that cue.
ServiceLocalDeathMusic:
    LDA $07B1
    CMP #$01
    BEQ @done
    CMP #$40
    BEQ @done
    LDA $FC
    CMP #$01
    BEQ @done
    ORA $FB
    ORA $F4
    ORA $07B1
    BNE CancelLocalDeathMusic
    LDA LocalDeathMusic
    STA $FB
    JMP CancelLocalDeathMusic
@done:
    RTS

; One bounded spawn search per HUD service tick. Carry requests a native
; checkpoint reload when no living anchor or safe floor remains.
ServiceLocalRespawns:
    LDA $E2
    CMP #$01
    BNE @transition
    LDA $E3
    CMP #$03
    BNE @transition
    LDA $07F8
    ORA $07F9
    ORA $07FA
    BNE @clock_running
    JSR CancelLocalDeathMusic
    ; Let the native TIME UP sequence finish. Restore waiting lives
    ; only at the checkpoint dispatcher to avoid charging them twice.
    LDA $075A
    AND $075B
    AND $01AE
    AND $01AF
    BPL @idle
    SEC
    RTS
@transition:
    ; Do not interrupt the incoming area, time-up or game-over music.
    JSR CancelLocalDeathMusic
    LDA #$00
    CLC
    RTS
@clock_running:
    LDA PendingCount
    BPL @waiting
    JSR ServiceLocalDeathMusic
    LDA PendingCount
    AND #$7F
    BEQ @idle
@waiting:
    LDA $DF
    BNE @idle
    LDX #$03
@timer:
    LDA RespawnTimers,X
    BEQ @next
    CMP #$01
    BEQ @next
    DEC RespawnTimers,X
@next:
    DEX
    BPL @timer
    LDX #$00
@find:
    LDA RespawnTimers,X
    CMP #$01
    BEQ @ready
    INX
    CPX #$04
    BCC @find
@idle:
    LDA #$00
    CLC
    RTS
@ready:
    STX RespawnActor
    JSR FindRespawnAnchor
    LDX RespawnActor
    LDA RespawnAttempts,X
    AND #$03
    STA Candidate
    JSR TryRespawnSite
    BCS @spawn
    LDX RespawnActor
    INC RespawnAttempts,X
    LDA RespawnAttempts,X
    CMP #$08
    BCC @idle
    ; Only a wholly inactive party may request a collective checkpoint.
    LDA $075A
    AND $075B
    AND $01AE
    AND $01AF
    BPL @idle
    SEC
    RTS
@spawn:
    LDX RespawnActor
    JSR SpawnLocalActor
    LDA #$00
    CLC
    RTS

FindRespawnAnchor:
    LDX #$00
@loop:
    JSR ReadActorPosition
    BMI @next
    LDA $04
    CMP #$01
    BNE @next
    LDA $05
    CMP #$08
    BNE @next
    LDA $03
    CMP #$D0
    BCS @next
    LDA $01
    STA AnchorX
    LDA $02
    STA AnchorPage
    LDA $03
    STA AnchorY
    RTS
@next:
    INX
    CPX #$04
    BCC @loop
    ; No survivor is available: use the middle of the visible playfield.
    LDA $071C
    CLC
    ADC #$80
    STA AnchorX
    LDA $071A
    ADC #$00
    STA AnchorPage
    LDA #$B0
    STA AnchorY
    RTS

; X = physical identity, A = lives (N indicates inactive).
; Output $01/02 world x, $03 y, $04 y-page, $05 task.
ReadActorPosition:
    CPX #$02
    BCS @extra
    LDA $8B,X
    STA $01
    LDA $6F,X
    STA $02
    LDA $C3,X
    STA $03
    LDA $A7,X
    STA $04
    LDA $0C,X
    STA $05
    LDA $075A,X
    RTS
@extra:
    LDA $017C,X
    STA $01
    LDA $017A,X
    STA $02
    LDA $0180,X
    STA $03
    LDA $017E,X
    STA $04
    LDA $016E,X
    STA $05
    LDA $01AC,X
    RTS

TryRespawnSite:
    LDX Candidate
    LDA AnchorX
    CLC
    ADC SpawnOffsets,X
    STA SpawnX
    LDA AnchorPage
    ADC SpawnOffsetPages,X
    STA SpawnPage
    ; Align the two-tile-tall native actor box to a single metatile column.
    LDA SpawnX
    AND #$F0
    STA SpawnX
    SEC
    SBC $071C
    TAY
    LDA SpawnPage
    SBC $071A
    BNE @early_unsafe
    CPY #$10
    BCC @early_unsafe
    CPY #$E0
    BCS @early_unsafe
    ; Probe at anchor height, then down at most two metatile rows.
    LDA AnchorY
    AND #$F0
    CMP #$30
    BCC @early_unsafe
    CLC
    ADC #$20
    STA FloorRow
    JMP @floor
@early_unsafe:
    CLC
    RTS
@floor:
    LDA FloorRow
    CMP #$E0
    BCS @unsafe
    ; Block buffer base 0500/05D0, column plus (pixel-row - 32).
    SEC
    SBC #$20
    STA $00
    LDA SpawnX
    LSR A
    LSR A
    LSR A
    LSR A
    ORA $00
    STA $00
    LDA #$05
    STA $01
    LDA SpawnPage
    AND #$01
    BEQ @pointer
    LDA $00
    CLC
    ADC #$D0
    STA $00
    BCC @pointer
    INC $01
@pointer:
    LDA $0A
    BEQ @body_clear
    LDY #$00
    LDA ($00),Y
    TAX
    LDA $6D00,X
    AND #$81
    CMP #$01
    BNE @lower
@body_clear:
    LDY #$00
    LDA FloorRow
    SEC
    SBC #$20
    STA SpawnY
    ; Both body rows must be empty (coins/hidden blocks are conservatively
    ; rejected as well). No pipe or special-object top is accepted.
    LDA $00
    SEC
    SBC #$10
    STA $00
    BCS @body1
    DEC $01
@body1:
    LDA ($00),Y
    BNE @unsafe
    LDA $00
    SEC
    SBC #$10
    STA $00
    BCS @body2
    DEC $01
@body2:
    LDA ($00),Y
    BNE @unsafe
    JMP CheckSpawnActors
@lower:
    LDA FloorRow
    CLC
    ADC #$10
    STA FloorRow
    SEC
    SBC AnchorY
    CMP #$50
    BCC @floor
@unsafe:
    CLC
    RTS

; Conservative horizontal separation from living actors and active enemies.
CheckSpawnActors:
    LDX #$00
@actor:
    JSR ReadActorPosition
    BMI @next
    JSR SpawnDistance
    CMP #$10
    BCC @unsafe
@next:
    INX
    CPX #$04
    BCC @actor
    LDX #$00
@enemy:
    LDA $0F,X
    BEQ @enemy_next
    LDA $8D,X
    STA $01
    LDA $71,X
    STA $02
    JSR SpawnDistance
    CMP #$20
    BCC @unsafe
@enemy_next:
    INX
    CPX #$06
    BCC @enemy
    SEC
    RTS
@unsafe:
    CLC
    RTS

SpawnDistance:
    LDA $01
    SEC
    SBC SpawnX
    TAY
    LDA $02
    SBC SpawnPage
    BEQ @positive
    CMP #$FF
    BNE @far
    TYA
    EOR #$FF
    CLC
    ADC #$01
    RTS
@positive:
    TYA
    RTS
@far:
    LDA #$FF
    RTS
SpawnOffsets:
    .db $E0,$F0,$D0,$20
SpawnOffsetPages:
    .db $FF,$FF,$FF,$00

SpawnLocalActor:
    LDA #$00
    STA RespawnTimers,X
    STA RespawnAttempts,X
    DEC PendingCount
    CPX #$02
    BCS SpawnExtra
    LDA $075A,X
    AND #$7F
    STA $075A,X
    LDA SpawnX
    STA $8B,X
    LDA SpawnPage
    STA $6F,X
    LDA SpawnY
    STA $C3,X
    LDA #$01
    STA $A7,X
    STA $1C,X
    STA $013A,X
    LDA #$08
    STA $0C,X
    LDA #$08
    STA $0798,X
    LDA #$FF
    STA $047E,X
    LDA #$00
    STA $24,X
    STA $E5,X
    STA $3D,X
    STA $56,X
    STA $0419,X
    STA $0439,X
    STA $0400,X
    STA $0701,X
    STA $0707,X
    STA $0709,X
    STA $045B,X
    STA $070B,X
    STA $070D,X
    STA $0711,X
    STA $06C7,X
    STA $06C9,X
    STA $03D0,X
    TXA
    STA $03C3,X
    LDA $0A
    BEQ @swimming
    LDA #$00
    BEQ @swim
@swimming:
    LDA #$01
@swim:
    STA $014F,X
    RTS
SpawnExtra:
    DEX
    DEX
    LDA $01AE,X
    AND #$7F
    STA $01AE,X
    LDA SpawnX
    STA $017E,X
    LDA SpawnPage
    STA $017C,X
    LDA SpawnY
    STA $0182,X
    LDA #$01
    STA $0180,X
    STA $0174,X
    STA $0186,X
    LDA #$08
    STA $0170,X
    LDA #$08
    STA $01B6,X
    LDA #$FF
    STA $0198,X
    LDA #$00
    STA $0176,X
    STA $0184,X
    STA $0178,X
    STA $017A,X
    STA $0190,X
    STA $0192,X
    STA $0194,X
    STA $01A4,X
    STA $01A6,X
    STA $01AA,X
    STA $019A,X
    STA $6204,X
    STA $018E,X
    STA $620A,X
    STA $01A0,X
    STA $01A2,X
    STA $019C,X
    STA $6236,X
    LDA #$02
    STA $018C,X
    LDA $0A
    BEQ @swimming
    LDA #$00
    BEQ @swim
@swimming:
    LDA #$01
@swim:
    STA $0188,X
    RTS

PrepareCollectiveDeath:
    JSR CancelLocalDeathMusic
    LDA $7FFE
    BEQ @return
    SEC
    SBC #$01
    AND $7FFE
    BEQ @return
    LDA $07F8
    ORA $07F9
    ORA $07FA
    BNE @restore
    LDX #$01
@mark:
    LDA $075A,X
    BMI @extra
    LDA #$06
    STA $0C,X
@extra:
    LDA $01AE,X
    BMI @next
    LDA #$06
    STA $0170,X
@next:
    DEX
    BPL @mark
@restore:
    JSR RestoreWaitingLives
@return:
    ; Tail-transfer via the fixed mapper stub into the bank-3 prologue.
    LDA #$D4
    PHA
    LDA #$EC
    PHA
    LDA #$03
    JMP $F2A5

RestoreWaitingLives:
    LDX #$01
@both:
    LDA RespawnTimers,X
    BEQ @extra
    LDA $075A,X
    AND #$7F
    STA $075A,X
    LDA #$01
    STA $A7,X
    LDA #$08
    STA $0C,X
@extra:
    LDA RespawnTimers+2,X
    BEQ @next
    LDA $01AE,X
    AND #$7F
    STA $01AE,X
    LDA #$01
    STA $0180,X
    LDA #$08
    STA $0170,X
@next:
    LDA #$00
    STA RespawnTimers,X
    STA RespawnTimers+2,X
    DEX
    BPL @both
    STA PendingCount
    RTS
