; Fixed-bank cartridge boot and scanline IRQ. These register addresses use
; the intermediate VRC6a ordering, translated for mapper 26 by the builder.
.org $FE1D
FrameAlreadyRunning:
    INC $03F0
    LDA #$00
    JSR $8D0F
    JMP $FF1D

Nmi:
    CLI
    PHA
    LDA #$02
    STA $F001
    LDA $076D
    AND #$FE
    STA $2000
    DEC $074C
    BMI $FE1D

    ; Keep the left-edge clip and screen blanking through OAM and VRAM updates.
    LDA $076E
    AND #$E6
    LDY $0769
    BNE @store_mask
    LDA $076E
    ORA #$1E
@store_mask:
    STA $076E
    AND #$E7
    STA $2001
    LDA #$02
    STA $4014
    LDX $0768
    LDA $FDF5,X
    STA $00
    LDA $FE08,X
    STA $01
    JSR $8D09
    STA $2006
    STA $2006
    LDX $076E
    STX $2001

    ; Release the consumed video queue, then service audio and the pads.
    TAY
    LDX $0768
    CPX #$06
    BNE @clear_queue
    INY
@clear_queue:
    LDX $FE1B,Y
    STA $0300,X
    STA $0301,X
    STA $0768
    STA $8000
    JSR $8000
    JSR $8D23
    LDA #$02
    STA $8000
    LDA $076B
    LSR A
    BCS $FEC0
    LDA $DF
    BEQ $FEA5

    ; The builder installs frame timers and NMI bridges into this reservation.
    .pad $FEED,$FF
    LDA $076B
    LSR A
    BCS @return
    JSR $8000
    LDY $074D
    LDA $06DC
    BPL @ascending_oam
    LDA #$F8
    JSR $8026
    BCC @next_direction
@ascending_oam:
    TYA
    BEQ @next_direction
    JSR $8017
@next_direction:
    LDA $06DC
    BNE @reverse_direction
    LDA #$84
    STA $06DC
@reverse_direction:
    EOR #$78
    STA $06DC
    STA $074D
@return:
    PLA
    INC $074C
    RTI

    .pad $FF22,$FF
Irq:
    STA $F002
    PHA
    JSR SetSplitScroll
    LDA $2002
    BPL @restore
    LDA #$A1
    STA $F000
@restore:
    PLA
    RTI

SetSplitScroll:
    LDA $073F
    STA $2005
    LDA $0740
    STA $2005
    ; The build links the CHR/PPU callback here once the engine is assembled.
    .pad $FF44,$FF
    NOP
    NOP
    NOP
    RTS

    .pad $FF48,$FF
Reset:
    SEI
    LDA #$A0
    STA $B003
    LDA #$02
    STA $8000
    LDA #$06
    STA $C000
    LDX #$00
    STX $F001
    STX $9003
    STX $9000
    STX $A000
    STX $B000
    STX $D000
    INX
    STX $D001
    INX
    STX $D002
    INX
    STX $D003
    INX
    STX $E000
    INX
    STX $E001
    INX
    STX $E002
    INX
    STX $E003
    LDA #$40
    STA $4017
    LDA $4015
    LDA #$BC
    STA $F000

    ; Preserve the original console and warm-boot checks.
    @ORIGINAL_RESET_CHECK@
    JSR $8EAE
    STA $4011
    STA $E2
    @ORIGINAL_RESET_VIDEO@
    JSR $8015
    JSR $8C88
    INC $0769
    LDA $076D
    ORA #$80
    JSR $8D16
    LDA #$01
    STA $074C
    CLI
WaitForFrame:
    JMP WaitForFrame

    .pad $FFFA,$FF
    .dw Nmi, Reset, Irq
