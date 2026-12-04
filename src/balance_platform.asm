; Optional balance path for a linked lift occupied only by the extra pair.
; The native balance motor still runs once and the first pair keeps its contacts.
RunBalanceWithExtraOwner:
.if BALANCE_SHARED_LOADS
    LDA #$00
    STA BalanceMixedActive
.endif
    LDA $076F
    CMP #$02
    BCC @native
    LDA $26,X
    BMI @native
.if BALANCE_EARLY_PHYSICS
    JSR BalanceAdvanceExtraPlayers
.endif
    LDA $03A1,X
    AND $03A7,X
.if BALANCE_SHARED_LOADS
    BMI @extra_only
    JSR BalanceSampleMixedContacts
    BCS @done
    JMP @native
@extra_only:
.else
    BPL @native
.endif
.if !BALANCE_SHARED_LOADS
    LDA #$03
    STA $C000
    LDA #$24
    JSR ColdPlatFilterP3P4
    LDA #$06
    STA $C000
    LDX $0B
    BCC @native
.endif
    JSR SwapPairsEntry
    LDX $0B
    JSR $DCB6
    LDA $03A1,X
    AND $03A7,X
    BMI @no_contact
    ; The weight test reads the linked lift's contact entries as well.
    LDY $26,X
    TYA
    PHA
    LDA $03A1,Y
    PHA
    LDA $03A7,Y
    PHA
    TYA
    CMP $03A1,X
    BEQ @first_contact
    LDA #$FF
@first_contact:
    STA $03A1,Y
    TYA
    CMP $03A7,X
    BEQ @second_contact
    LDA #$FF
@second_contact:
    STA $03A7,Y
    JSR $D498
    TSX
    LDY $0103,X
    PLA
    STA $03A7,Y
    PLA
    STA $03A1,Y
    PLA
    JMP @restore
@no_contact:
    JSR @restore
@native:
    JMP $D498
.if BALANCE_SHARED_LOADS
@done:
    RTS
.endif
@restore:
    JSR SwapPairsEntry
    LDX $0B
    LDA #$FF
    STA $03A1,X
    STA $03A7,X
    RTS

.if BALANCE_EARLY_PHYSICS
; Scoped to active linked platforms in normal gameplay. The main player
; pass consumes the flag and continues with shots/enemies/rendering only.
BalanceEarlyFlag = $62C0
BalanceEarlyPad3 = $62C1
BalanceEarlyPad4 = $62C2
BalanceAdvanceExtraPlayers:
    LDA BalanceEarlyFlag
    ORA $623C
    BNE @done
    LDA $E3
    CMP #$03
    BNE @done
    LDA $01BC
    STA $01CC
    LDA $01BD
    STA $01CD
    LDA $0B
    PHA
    LDA $0462
    PHA
    LDA $03D2
    PHA
    JSR PairB_RunMotion
    LDA $01CC
    STA BalanceEarlyPad3
    LDA $01CD
    STA BalanceEarlyPad4
    INC BalanceEarlyFlag
    PLA
    STA $03D2
    PLA
    STA $0462
    PLA
    STA $0B
    TAX
@done:
    RTS
.endif
