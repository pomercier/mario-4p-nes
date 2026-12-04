; The first and second contact samples use the same native detector after
; each owner's motion. Only the motor's weight queries use the merged state.
BalanceMixedActive = $62C3
BalanceMasterLoad = $62C4
BalanceLinkedLoad = $62C5
BalanceContacts = $62C6
BalanceForms = $62CA

BalanceSampleMixedContacts:
    LDA $03A1,X
    STA BalanceContacts
    LDA $03A7,X
    STA BalanceContacts+1
    JSR SwapPairsEntry
    LDX $0B
    JSR $DCB6
    LDA $03A1,X
    STA BalanceContacts+2
    LDA $03A7,X
    STA BalanceContacts+3
    JSR BalanceExtraRelease
    PHP
    JSR SwapPairsEntry
    LDX $0B
    LDA BalanceContacts
    STA $03A1,X
    LDA BalanceContacts+1
    STA $03A7,X
    PLP
    BCC @check_extra
    RTS
@check_extra:
    LDA BalanceContacts+2
    AND BalanceContacts+3
    BPL @collect
    CLC
    RTS
@collect:
    LDX #$01
@forms:
    LDA $E5,X
    STA BalanceForms,X
    LDA $0184,X
    STA BalanceForms+2,X
    DEX
    BPL @forms
    LDA #$00
    STA BalanceMasterLoad
    STA BalanceLinkedLoad
    LDX #$03
@owner:
    LDA BalanceContacts,X
    BMI @next
    LDY #$00
    CMP $0B
    BEQ @side
    INY
@side:
    ; The native form comparison distinguishes small from non-small.
    ; The maximum class on a side wins, with no mass added for extra riders.
    LDA BalanceForms,X
    BEQ @light
    LDA #$02
    BNE @store
@light:
    LDA BalanceMasterLoad,Y
    BNE @next
    LDA #$01
@store:
    STA BalanceMasterLoad,Y
@next:
    DEX
    BPL @owner
    LDX $0B
    LDA BalanceMasterLoad
    BEQ @done
    LDA BalanceLinkedLoad
    BEQ @done
    INC BalanceMixedActive
@done:
    CLC
    RTS

BalanceExtraRelease:
    LDA $1E,X
    BNE @no
    LDY $26,X
    LDA $C5,X
    CMP #$2E
    BCC @linked_rider
    LDA $00C5,Y
    CMP #$2E
    BCS @no
    TXA
    JMP @check_rider
@linked_rider:
    TYA
@check_rider:
    CMP BalanceContacts
    BEQ @no
    CMP BalanceContacts+1
    BEQ @no
    CMP BalanceContacts+2
    BEQ @release
    CMP BalanceContacts+3
    BNE @no
@release:
    ; The original release routine reads the physical rider's coordinates
    ; and queues its world event while that rider's lane is mapped.
    JSR $D498
    SEC
    RTS
@no:
    CLC
    RTS

BalanceOpposedLoad:
    LDA BalanceMixedActive
    BNE @equal
    JMP $D6B6
@equal:
    LDA #$00
    RTS

BalanceCompareForms:
    LDA BalanceMixedActive
    BNE @mixed
    JMP $D6DC
@mixed:
    LDX $EE
    LDA BalanceContacts,X
    LDX $0B
    CMP $0B
    BEQ @master
    LDA BalanceLinkedLoad
    CMP BalanceMasterLoad
    JMP @weight
@master:
    LDA BalanceMasterLoad
    CMP BalanceLinkedLoad
@weight:
    BEQ @done
    ; Report the heavier lane in carry, in the native motor's lane order.
    LDA #$00
    ROL A
    EOR $EE
    LSR A
    LDA #$01
@done:
    RTS
