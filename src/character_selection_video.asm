
DrawPreviewScreen:
    ; The title leaves different animated CHR banks mapped for 1/2 and
    ; 3/4 players. Bind the banks containing the four life portraits.
    LDA #$10
    STA $D001
    LDA #$8F
    STA $D003
    BIT $2002
    LDA #$20
    STA $2006
    LDA #$00
    STA $2006
    LDY #$08
@page:
    LDX #$00
@clear:
    TYA
    AND #$03
    CMP #$01
    LDA #$24
    BNE @blank
    CPX #$C0
    BCC @blank
    LDA #$00
@blank:
    STA $2007
    INX
    BNE @clear
    DEY
    BNE @page
    LDA #$3F
    STA $2006
    LDA #$00
    STA $2006
    LDX #$00
@palette:
    LDA PreviewPalette,X
    STA $2007
    INX
    CPX #$20
    BCC @palette
    LDX #$00
@packet:
    LDA PreviewPackets,X
    BEQ @sprites
    STA $2006
    INX
    LDA PreviewPackets,X
    STA $2006
    INX
    LDY PreviewPackets,X
@write:
    INX
    LDA PreviewPackets,X
    STA $2007
    DEY
    BNE @write
    INX
    BNE @packet
@sprites:
    LDA #$20
    STA $2006
    LDA #$EC
    STA $2006
    LDA SelectionPortCount
    STA $2007
    LDA #$20
    STA $2006
    LDA #$F4
    STA $2006
    LDA SelectionPortCount
    CMP #$01
    BEQ @singular
    LDA #$1C
    BNE @count_suffix
@singular:
    LDA #$24
@count_suffix:
    STA $2007
    LDX #$00
@empty_oam:
    LDA #$F8
    STA $0200,X
    INX
    BNE @empty_oam
    ; Let the intermission renderer fill the four portraits. Only reposition
    ; the resulting OAM records to fit the menu rows.
    LDA $076F
    PHA
    LDA #$03
    STA $076F
    JSR LifeScreenDraw
    PLA
    STA $076F
    LDX #$03
@portrait:
    LDY LifeIconOam,X
    LDA #$04
    STA MarkerPort
@tile:
    LDA $0200,Y
    SEC
    SBC PortraitYOffset,X
    STA $0200,Y
    LDA $0203,Y
    SEC
    SBC #$1F
    STA $0203,Y
    INY
    INY
    INY
    INY
    DEC MarkerPort
    BNE @tile
    DEX
    BPL @portrait
    LDA #$00
    STA $2003
    LDA #$02
    STA $4014
    JMP ResetPreviewScroll

; Each physical controller owns a fixed three-tile column. A shared
; hover cannot obscure any other player. The dash denotes an unlocked
; cursor, the existing orange tile denotes a confirmed choice.
PreparePreviewMarkers:
    LDX #47
    LDA #$24
@blank:
    STA SelectionMarkers,X
    DEX
    BPL @blank
    LDX #$00
@port:
    LDY SelectionCursor,X
    LDA MarkerRowOffset,Y
    CLC
    ADC MarkerPortOffset,X
    TAY
    LDA #$19
    STA SelectionMarkers,Y
    TXA
    CLC
    ADC #$01
    STA SelectionMarkers+1,Y
    LDA SelectionBit,X
    BIT SelectionReady
    BEQ @unlocked
    LDA #$CE
    BNE @status
@unlocked:
    LDA #$28
@status:
    STA SelectionMarkers+2,Y
    INX
    CPX SelectionPortCount
    BCC @port
    RTS

WaitPreviewVblank:
    BIT $2002
@wait:
    BIT $2002
    BPL @wait
    RTS

; Bounded transfer: 48 tiles and four address pairs, well within NTSC
; vblank. No serial polling or conditional selection work in this span.
DrawPreviewMarkers:
    LDX #$00
    LDY #$00
@row:
    LDA MarkerRowHigh,X
    STA $2006
    LDA MarkerRowLow,X
    STA $2006
    .rept 12
        LDA SelectionMarkers,Y
        STA $2007
        INY
    .endr
    INX
    CPX #$04
    BCC @row
ResetPreviewScroll:
    BIT $2002
    LDA #$10
    STA $2000
    LDA #$00
    STA $2005
    STA $2005
    RTS

MarkerRowHigh:
    .db $21,$21,$22,$22
MarkerRowLow:
    .db $51,$B1,$11,$71
MarkerRowOffset:
    .db 0,12,24,36
MarkerPortOffset:
    .db 0,3,6,9
PreviewPalette:
    .db $0F,$30,$27,$15,$0F,$30,$27,$15
    .db $0F,$30,$27,$15,$0F,$30,$27,$15
    .db $0F,$18,$16,$27,$0F,$19,$30,$27
    .db $0F,$16,$30,$27,$0F,$0C,$3C,$1C
PortraitYOffset:
    .db $1D,$25,$2D,$35
