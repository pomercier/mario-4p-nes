; This region belonged to the timer loop moved to PRG bank 0. The NMI now
; jumps over it. This replaces the native JSR $C06E inside the intact loop.
.org $FEA0
EmptyEnemyBatchGate:
.if BATCH_ENEMY_TAIL
    CPX #$02
    BCS EnemyLoopNative
.else
    CPX #$00
    BNE EnemyLoopNative
.endif
.if EARLY_ENEMY_BATCH_REJECTION
    ; The first occupied slot already disqualifies the whole batch. Check
    ; it while bank 6 is still mapped and avoid the rejected bank call.
.if BATCH_ENEMY_TAIL
    LDA $0F,X
.else
    LDA $0F
.endif
    BNE EnemyLoopNative
.endif
    LDA #$01
    STA $C000
    JSR $CC00
.if !EARLY_ENEMY_BATCH_REJECTION
    PHP
.endif
    LDA #$06
    STA $C000
.if !EARLY_ENEMY_BATCH_REJECTION
    PLP
.endif
    BCS EnemyLoopNative
    RTS
EnemyLoopNative:
    LDA $8D,X
    STA $6260,X
    JMP $C06E
