; Bank 6. Skip the redundant opposite-player overlap test at $D9A6 when
; $0480,X bit 0 is already clear, and inline LDY $FDE2,X in place of $DE15.
; Preserves all persistent RAM, X=$0B on exit, and exact $0480,X clearing
; when bit 0 is set. Uses the four unused NOPs at $D969..$D96C for the cold tail.
.org $D969
ClearContactBit:
    DEC $0480,X
    RTS

.org $D99A
    LDY $FDE2,X
    STY $06
    JSR $E59D
    LDX $0B
    BCS HitEnemy
    LDA $0480,X
    LSR A
    BCC ContactDone
    LDY $EE
    LDA $0798,Y
    BNE ClearContactBit
    LDX $6279,Y
    LDY $06
    JSR $E5A3
    LDX $0B
    BCC ClearContactBit
    NOP
    NOP
ContactDone:
    RTS
HitEnemy:
