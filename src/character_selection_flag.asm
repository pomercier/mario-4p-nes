; The flag object runs once, in the native pair's context. An empty first
; pair cannot lower the flag when only an extra actor is on the pole.
.org $7E00
UpdateSelectedFlagpole:
    LDA $01C8
    CMP #$44
    BCS NativeFlagpoleEntry
    LDA $075A
    AND $075B
    BPL NativeFlagpoleEntry
    LDA $0170
    CMP #$04
    BEQ @extra
    LDA $0171
    CMP #$04
    BNE NativeFlagpoleEntry
@extra:
    LDA $0461
    PHA
    JSR PrepareSelectedPair
    JSR NativeFlagpoleEntry
RestoreSelectedPair:
    JSR $F5E0
    PLA
    STA $0461
    RTS

PrepareSelectedPair:
    JSR $F5E0
    LDA $075A
    ORA $075B
    AND #$80
    EOR #$80
    STA $0461
    RTS

NativeFlagpoleEntry:
    LDX #$01
    JSR $B81A
    JMP $B7D3

.pad $7E50,$EA
; The scroll lock normally releases after the actor steps down from the
; pole platform. A sparse party can reach the right edge before that step.
; Release at the edge too, during the native automatic walk to the castle.
SelectedExitScroll:
    LDA $0723
    BEQ @continue
    LDA $C3,X
    CMP #$AE
    BCS @unlock
    LDA $8B,X
    SEC
    SBC $071C
    CMP #$EF
    BNE @continue
@unlock:
    LDA #$20
    STA $FC
    LDA #$00
    STA $0723
@continue:
    JMP $B1B4

; After the native first-pair loop, require a living extra actor before
; entering the pair swap. This also prevents recursion after game over.
SelectedTimerIfExtra:
    LDA $01AE
    AND $01AF
    BMI @done
    JMP $7EF3
@done:
    JMP $B710
.if $ > $7E80
    .error "Selector exit adapter exceeds its WRAM reservation"
.endif
