; Bank 3, reached only on the low-origin frames that would otherwise
; recycle a descending OAM window. Use the existing ascending allocator
; for the Lakitu/Spiny stage, with no change to fire-form or IRQ timing.
.org $D675
    LDA $E2
    CMP #$01
    BNE @done
    LDA $E4
    CMP #$03
    BNE @done
    LDA $075C
    BNE @done
    LDY #$40
@done:
    JMP $C62D
