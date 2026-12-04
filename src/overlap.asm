; E5A3's inclusive overlap test, with the common nonwrapped left-side
; comparison first. Keep its return registers and both wrapped cases.
.org $E5A3
    LDA #$01
    STA $07
NextAxis:
    LDA $04A0,Y
    CMP $04A0,X
    BCS LeftAtOrPastX
    LDA $04A2,X
    CMP $04A0,X
    BCC WrappedX
    LDA $04A2,Y
CompareLeftEdge:
    CMP $04A0,X
    BCS AxisOverlap
    RTS
WrappedX:
    LDA $04A0,Y
    CMP $04A2,X
    BCC WrappedXOverlap
    BEQ AxisOverlap
    LDA $04A2,Y
    CMP $04A0,Y
    BCC AxisOverlap
    JMP CompareLeftEdge
LeftAtOrPastX:
    BEQ AxisOverlap
    CMP $04A2,X
    BCC AxisOverlap
    BEQ AxisOverlap
    CMP $04A2,Y
    BCC NoOverlap
    BEQ ClearCarry
    LDA $04A2,Y
    CMP $04A0,X
    BCS AxisOverlap
ClearCarry:
    CLC
NoOverlap:
    RTS
WrappedXOverlap:
    LDA $04A2,X
AxisOverlap:
    INX
    INY
    DEC $07
    BPL NextAxis
    SEC
    RTS
