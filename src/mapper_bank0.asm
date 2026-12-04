; Fixed layout services for the sound and title bank.
; The mapper writes its bank number over the same CPU window at $8000.
.org $8000
    LDA $E2

.pad $8D23,$FF
    JMP ReadControllerSerial

.pad $8D93,$EA
LoadTitlePackets:
    LDY #$00
@first_page:
    LDA $8F00,Y
    STA $0300,Y
    INY
    BNE @first_page
@second_page:
    LDA $9000,Y
    STA $0400,Y
    INY
    CPY #$80
    BNE @second_page
    RTS

.pad $8E00,$EA
ReadControllerSerial:
    LDX #$01
    STX $4016
    DEX
    STX $4016
    INX
    ; A sentinel in port 2 indicates the end of each eight-bit read.
    STX $01
@first_pair:
    LDA $4016
    ROR A
    ROL $00
    LDA $4017
    ROR A
    ROL $01
    BCC @first_pair
    LDX #$01
    STX $03
@second_pair:
    LDA $4016
    ROR A
    ROL $02
    LDA $4017
    ROR A
    ROL $03
    BCC @second_pair
    LDX #$01
    STX $05
@signature:
    LDA $4016
    ROR A
    ROL $04
    LDA $4017
    ROR A
    ROL $05
    BCC @signature

; The controller-publication routine is assembled separately into this gap.
.pad $8EA4,$FF
UpdatePause:
    LDA $E3
    CMP #$03
    BNE @done
    LDA $076C
    BEQ @check_start
    DEC $076C
    RTS
@check_start:
    LDA $06F6
    ORA $06F7
    ORA $6106
    ORA $6107
    AND #$10
    BEQ @released
    LDA $076B
    AND #$80
    BNE @done
    LDA #$2B
    STA $076C
    LDA $076B
    TAY
    INY
    STY $FA
    EOR #$01
    ORA #$80
    BNE @store
@released:
    LDA $076B
    AND #$7F
@store:
    STA $076B
@done:
    RTS

.pad $8F00,$FF
