; Selector-only resident display helpers. The physical controller owns
; a display destination; native score/coin accounting remains identity-based.
.org $6041
FilterNativeHud:
    CPY #$34
    BNE @done
    LDA #$09
    STA $C000
    JSR OrderedNativeHeader
    LDA #$06
    STA $C000
@done:
    LDA #$00
    RTS

FilterCompactHud:
    LDA #$09
    STA $C000
    JSR OrderedCompactHeader
    LDA #$03
    STA $C000
    JMP $C9AD

SelectedStatusNumbers:
    ; Prebound destination bytes are zero for unselected identities.
    ; Keep the native decimal producer and its queue cutoff untouched.
    CLC
    ADC #$01
    AND #$0F
    CMP #$06
    BCS @done
    LDY $0300
    CPY #$70
    BCS @done
    TAX
    LDA $01C8
    CMP #$44
    BCS @extra
    LDA StatusAddressA,X
    JMP @route
@extra:
    LDA StatusAddressB,X
@route:
    BEQ @done
    STA StatusDestination+1
    TXA
    JMP $8D43
@done:
    RTS

StatusDestination:
    LDA #$F0
    RTS
StatusAddressA:
    .db $F0,$00,$00,$00,$00,$7A
StatusAddressB:
    .db $F0,$00,$00,$00,$00,$7A
PortIdentity:
    .db $04,$04,$04,$04

; Only the native cold case (an actor state below eight) enters here.
SelectedTimerFallback:
    CMP #$02
    BEQ @state2
    TXA
    BNE @finish
    LDA $077E
    BNE @finish
    LDA $075A
    AND $075B
    BPL @finish
    JMP SelectedTimerIfExtra
@state2:
    JMP $B6A1
@finish:
    JMP $B710

; Called only for pose IDs outside the native 0..25 range. The marker
; carries the animation phase; retain the native climb OAM geometry.
FlagPoseAttributes:
    CMP #$1C
    BCS @fallback
    LDA $0C,X
    CMP #$04
    BNE @fallback
    LDA $045D,X
    AND #$08
    STA $00
    LDA $E5,X
    BEQ @small
    LDA #$40
    BNE @restore
@small:
    LDA #$A0
@restore:
    ORA $00
    STA $045D,X
    LDA $00
    LSR A
    LSR A
    LSR A
    STA $00
    LDA $E5,X
    ASL A
    CLC
    ADC $00
    CPX #$00
    BEQ @bind
    ORA #$40
@bind:
    STA $01C6,X
    RTS
@fallback:
    LDA #$17
    JMP $F7C4
