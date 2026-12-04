; Exact replacement leaf for bank5 $BE2F, mapped at bank3 $DF00.
; A/X and V/I/D are preserved; no RAM is touched.
; Match: Y=native table index, C=1/Z=1/N=0.
; Miss:  Y=$FF, C=0/Z=0/N=1.
; No ADC/SBC: decimal mode and overflow cannot affect classification.
FastBrickClassifier:
    CMP #$55
    BCC FastBrickMiss
    CMP #$61
    BCC FastBrickRange
    LDY #$01
    CMP #$C0
    BEQ FastBrickMatch
    DEY
    CMP #$C1
    BEQ FastBrickMatch
FastBrickMiss:
    LDY #$FF
    CLC
    RTS
FastBrickRange:
    PHA
    TAY
    LDA FastBrickRangeIndices-$55,Y
    TAY
    PLA
FastBrickMatch:
    ; A equals this entry. CMP reproduces the native success flags exactly.
    CMP FastBrickNativeTiles,Y
    RTS
FastBrickRangeIndices:
    .db $04,$05,$06,$07,$08,$09,$0A,$0B,$0C,$0D,$02,$03
FastBrickNativeTiles:
    .db $C1,$C0,$5F,$60,$55,$56,$57,$58,$59,$5A,$5B,$5C,$5D,$5E
FastBrickClassifier_End:
