; Native climbing-pose entry. The flag descent moves the actor through
; the shared scripted pole routine; it may leave vertical speed at zero.
; Select a stable alternating pose from the engine clock for extra actors,
; without changing movement, facing, collisions, or native Mario/Luigi.
.org $B086
    LDY #$05
    LDA $01C8
    CMP #$44
    BCC @native
    LDA $0C,X
    CMP #$04
    BNE @native
    ; The scripted flag descent cannot throw. Clear only the throw-pose
    ; countdown so the renderer binds the dedicated marker before drawing.
    LDA #$00
    STA $0711,X
    LDA $09
    AND #$08
    ORA #$D0
    RTS
@native:
    LDA $56,X
    BEQ @still
    JSR $F2F1
    JMP $F2CD
@still:
    JMP $F286
