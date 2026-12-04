; Bank 4, reclaimed unused HUD helper since V16.
; Inline the native player's relative coordinates and tail-call its exact box
; routine. Native offscreen calculation still runs separately before this.
.org $8470
PlayerRelativeBox:
    LDX $EE
    LDY #$00
    LDA $C3,X
    STA $03B8
    LDA $8B,X
    SEC
    SBC $071C
    STA $03AD
    JMP $E51A
