; Selector-only resident display helpers. $6000..$6040 is projectile RAM;
; $6100 starts the VRAM queue. This allocation ends before that queue.
.org $6041
FilterNativeHud:
    CPY #$34
    BNE @done
    LDA $076F
    CMP #$01
    BNE @done
    LDA $7FFE
    AND #$01
    BNE @done
    ; Native HUD header, Mario's twelve tiles (including coin glyph).
    ; The selected status dispatcher suppresses his separate digit packets.
    LDX #$0B
    LDA #$24
@blank:
    STA $0304,X
    DEX
    BPL @blank
@done:
    LDA #$00
    RTS

FilterCompactHud:
    ; Y is the compact packet's append offset plus five. Its rows are
    ; literal packets of 31 tiles; blank each unselected identity's field.
    TYA
    SEC
    SBC #$05
    STA HudBase
    LDX #$03
@slot:
    LDA $7FFA,X
    CMP #$04
    BCC @next
    LDA HudOffsets,X
    CLC
    ADC HudBase
    TAY
    TXA
    PHA
    LDA HudWidths,X
    TAX
    LDA #$24
@blank:
    STA $0301,Y
    INY
    DEX
    BNE @blank
    PLA
    TAX
@next:
    DEX
    BPL @slot
    JMP $C9AD
HudOffsets:
    .db $03,$11,$25,$33
HudWidths:
    .db $0D,$0C,$0D,$0C
HudBase:
    .db $00

SelectedStatusNumbers:
    ; Same packet format, queue cutoff and pair-B address adjustment as
    ; the native status dispatcher. The two prebound masks use its index:
    ; high score, P1 score, P2 score, P1 coins, P2 coins, shared timer.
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
    BEQ @extra
    LDA StatusMaskA,X
    BEQ @done
@native:
    TXA
    JMP $8D43
@extra:
    CPX #$05
    BCS @native
    TXA
    BEQ @native
    LDA StatusMaskB,X
    BEQ @done
    TXA
    JSR $8D43
    LDX $02
    LDA $0302,X
    CLC
    ADC #$40
    STA $0302,X
@done:
    RTS
StatusMaskA:
    .db $01,$00,$00,$00,$00,$01
StatusMaskB:
    .db $01,$00,$00,$00,$00,$01


; Only the native cold case (an actor state below eight) enters here.
; Normal gameplay keeps its original timer loop and cycle budget.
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
