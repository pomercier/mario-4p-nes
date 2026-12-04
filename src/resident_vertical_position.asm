; The fused bar exits through $8D62 before reaching this former segment worker.
; Native enemy and platform gravity still enters $BFFE.
.org $CEB3
GravityVerticalPosition:
    LDA #$04
    STA $02
    LDA #$00
AccumulateVerticalPosition:
    PHA
    BIT $01C8
    BVC NativeVerticalPosition
    LDA $0190,X
    CLC
    ADC $0439,X
    STA $0190,X
    JMP $C009
NativeVerticalPosition:
    LDA $0419,X
    CLC
    ADC $0439,X
    STA $0419,X
    JMP $C009

AccumulateSwimPosition:
    BIT $01C8
    BVC NativeSwimPosition
    LDA $0190,X
    CLC
    ADC $0439,X
    STA $0190,X
    JMP $B2BE
NativeSwimPosition:
    LDA $0419,X
    CLC
    ADC $0439,X
    STA $0419,X
    JMP $B2BE

ClearVerticalPosition:
    ; The continuation reloads N/Z and compares the jump timer before
    ; reading carry. CMP leaves V intact and Y stays with the caller.
    LDA $01C8
    CMP #$44
    LDA #$00
    BCC ClearNativePosition
    STA $0190,X
    BCS ClearVelocityFraction
ClearNativePosition:
    STA $0419,X
ClearVelocityFraction:
    STA $0439,X
    JMP $B39A
