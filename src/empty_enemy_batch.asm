; The six native enemy calls repeat the same parse when all slots are empty
; and the next ordinary enemy is beyond the spawn boundary. Reproduce only
; that failed parse, including pending page changes and inactive coordinates.
; C=0 handled, C=1 run the complete native loop. No enemy is removed.
.org $CC00
TryEmptyEnemyBatch:
.if EARLY_ENEMY_BATCH_REJECTION
    LDA $10
.else
    LDA $0F
    ORA $10
.endif
    ORA $11
    ORA $12
    ORA $13
    ORA $14
    ORA $0110
    ORA $0111
    ORA $0112
    ORA $0113
    ORA $0114
    ORA $0115
.if BATCH_ENEMY_TAIL
    BNE BatchRejected
.else
    BEQ BatchCheckPhase
    JMP BatchRejected
.endif
BatchCheckPhase:
    LDA $071F
    AND #$07
    CMP #$07
    BEQ BatchFinished
    LDA $0745
    ORA $06CD
    ORA $06CB
    BNE BatchRejected
    LDA $0398
    CMP #$01
    BEQ BatchRejected
    LDA $EA
    CMP #$80
    BCC BatchRejected
    ; BFxx plus the indexed carry can enter the switched C000 window.
    CMP #$BF
    BCS BatchRejected
    LDY $0739
    LDA ($E9),Y
    CMP #$FF
    BEQ BatchEndOfData
    STA $00
    AND #$0F
    CMP #$0E
    BCS BatchRejected
    LDA $00
    AND #$F0
    STA $04
    INY
    LDA ($E9),Y
    STA $01
    LDA $073A
    STA $02
    LDA #$00
    STA $03
    LDA $01
    BPL BatchPageReady
    LDA $073B
    BNE BatchPageReady
    INC $02
    INC $03
BatchPageReady:
    LDA $071D
    CLC
    ADC #$30
    AND #$F0
    STA $07
    LDA $071B
    ADC #$00
    STA $06
    LDA $04
    CMP $071D
    LDA $02
    SBC $071B
    BCC BatchRejected
    LDA $07
    CMP $04
    LDA $06
    SBC $02
.if BATCH_ENEMY_TAIL
    BCC BatchCommit
.else
    BCS BatchRejected
    JMP BatchCommit
.endif
BatchRejected:
    SEC
    RTS
BatchEndOfData:
    LDY $0739
BatchFinished:
    LDX #$05
    STX $0B
    CLC
    RTS
BatchCommit:
    LDA $03
    BEQ BatchKeepPage
    INC $073B
    INC $073A
BatchKeepPage:
    LDA $02
.if BATCH_ENEMY_TAIL
    ; When slot zero has already executed, preserve its live coordinates.
    ; The pending parser record and its page progression apply to the
    ; unvisited suffix in exactly the same order as a full empty batch.
    CPX #$00
    BNE BatchTailPage
.endif
    STA $71
.if BATCH_ENEMY_TAIL
BatchTailPage:
.endif
    STA $72
    STA $73
    STA $74
    STA $75
    LDA $04
.if BATCH_ENEMY_TAIL
    CPX #$00
    BNE BatchTailX
.endif
    STA $8D
.if BATCH_ENEMY_TAIL
BatchTailX:
.endif
    STA $8E
    STA $8F
    STA $90
    STA $91
    LDA $01
    AND #$3F
    CMP #$2E
    BNE BatchSkipPowerupSlot
    LDA $02
    STA $76
    LDA $04
    STA $92
    LDY $0739
    JMP BatchFinished
BatchSkipPowerupSlot:
    LDY $0739
    INY
    JMP BatchFinished
