; Reuse the column of the preceding side probe. The native caller has not
; moved the player or changed the collision buffer between these probes.
; First probes skipped above the screen retain the native path.
; Fits inside the unreachable body of the replaced $E654 probe.
.org $E657
CachedSecondSideProbe:
    LDA $C3,X
    CMP #$20
    BCC SideProbeNative
    LDA $E630,Y
    CMP $E62F,Y
    BEQ SideProbeSameCell
    STY $04
    LDA $C3,X
    CLC
    ADC $E630,Y
    AND #$F0
    SEC
    SBC #$20
    STA $02
    TAY
    LDA ($06),Y
    STA $03
    LDY $04
    LDA $8B,X
    AND #$0F
    STA $04
SideProbeSameCell:
    LDA $03
    RTS
SideProbeNative:
    JMP $E650

FastPlayerClip:
    LDA $03D0,Y
    BNE PlayerClipNative
    LDY $EB
    LDA #$00
    CLC
    RTS
PlayerClipNative:
    JMP $F19F
