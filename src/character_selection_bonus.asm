; Called only for the end-of-stage time bonus, after the native timer
; decrement. Rotate through living physical identities, including pair B.
.org $7E80
SelectedTimeBonus:
    LDX $7EBF
    LDY #$04
@next:
    INX
    TXA
    AND #$03
    TAX
    CPX #$02
    BCS @extra_life
    LDA $075A,X
    JMP @test
@extra_life:
    LDA $01AC,X
@test:
    BPL @award
    DEY
    BNE @next
    ; Game over cannot award a bonus to an absent actor.
    RTS
@award:
    STX $7EBF
    TXA
    AND #$01
    STA $EE
    TAY
    LDA $BBC5,Y
    TAY
    LDA #$05
    STA $0139
    CPX #$02
    BCS @extra_score
    JSR $8D88
    JMP $D3C5
@extra_score:
    JMP $7DE6
.if $ > $7EBF
    .error "Selected time bonus exceeds menu transient reservation"
.endif
