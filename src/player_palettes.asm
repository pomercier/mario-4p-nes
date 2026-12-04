; Bank 1. Two independent native palettes; custom players keep palette 2.
.org $DD80
WritePlayerPalettes:
    LDX $0300
    LDA #$3F
    STA $0301,X
    LDA #$10
    STA $0302,X
    LDA #$08
    STA $0303,X
    LDY $0744
    BNE PaletteBackgroundReady
    LDY $0A
PaletteBackgroundReady:
    LDA $8434,Y
    STA $0304,X
    TYA
    PHA
    LDA $01C8
    CMP #$44
    BCC PalettePhysicalA
    LDA $0184
    LDY $0185
    BCS PaletteFormsReady
PalettePhysicalA:
    LDA $E5
    LDY $E6
PaletteFormsReady:
    STA $6230
    STY $6231
    CMP #$02
    BEQ PaletteMarioFire
    LDA #$18
    STA $0305,X
    LDA #$16
    BNE PaletteMarioStore
PaletteMarioFire:
    LDA #$16
    STA $0305,X
    LDA #$37
PaletteMarioStore:
    STA $0306,X
    LDA #$27
    STA $0307,X
    LDA #$0F
    STA $0308,X
    LDA $6231
    CMP #$02
    BEQ PaletteLuigiFire
    LDA #$19
    STA $0309,X
    LDA #$30
    BNE PaletteLuigiStore
PaletteLuigiFire:
    ; Keep the shared original fire highlights and use Luigi's native
    ; green in the red slot so simultaneous fire players are distinct.
    LDA #$19
    STA $0309,X
    LDA #$37
PaletteLuigiStore:
    STA $030A,X
    LDA #$27
    STA $030B,X
    LDA #$00
    STA $030C,X
    PLA
    TAY
    LDA #$FF
    STA $00
    TXA
    CLC
    ADC #$0B
    STA $0300
    RTS

.org $DE80
RefreshPlayerPalettes:
    LDA $01C8
    CMP #$44
    BCS PlayerPalettesCurrent
    LDA $E5
    CMP $6230
    BNE PlayerPalettesChanged
    LDA $E6
    CMP $6231
    BNE PlayerPalettesChanged
PlayerPalettesCurrent:
    RTS
PlayerPalettesChanged:
    JMP WritePlayerPalettes

; The native flag object releases only its two original actors. Broadcast
; the castle walk to every living participant, in physical (unswapped) order.
.org $DE9A
ShareLevelFinish:
    LDA $E2
    CMP #$01
    BNE SharedFinishDone
    LDA $E3
    CMP #$03
    BNE SharedFinishDone
    LDA $0C
    CMP #$05
    BEQ SharedFinishReady
    LDA $0D
    CMP #$05
    BEQ SharedFinishReady
    LDA $076F
    CMP #$02
    BCC SharedFinishDone
    LDA $0170
    CMP #$05
    BEQ SharedFinishReady
    LDA $0171
    CMP #$05
    BNE SharedFinishDone
SharedFinishReady:
    LDX #$01
SharedFinishActor:
    LDA $075A,X
    BMI SharedFinishExtra
    LDA #$05
    STA $0C,X
SharedFinishExtra:
    LDA $01AE,X
    BMI SharedFinishNext
    LDA #$05
    STA $0170,X
SharedFinishNext:
    DEX
    BPL SharedFinishActor
SharedFinishDone:
    RTS
