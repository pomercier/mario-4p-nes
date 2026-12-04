; Append left-to-right, two-tile PPU packets for a moving balance lift
; and its partner. Y identifies the current lift. The live buffer cursor
; in $0300 owns packet order and is advanced only for a visible row.
BalanceVramOffset = $0300
BalancePacketHigh = $0301
BalancePacketLow = $0302
BalancePacketLength = $0303
BalancePacketTiles = $0304
VramHigh = $01
VramLow = $00
BalancePage = $02
RopeTileLeft = $A2
RopeTileRight = RopeTileLeft + 1
EmptyBackgroundTile = $24
ReserveRopePacket = $F5D4
OffsetErasedRopeRow = $F5C8

QueueBalanceRope:
    LDY EnemySlot
    LDA $0058,Y
    ORA BalanceFraction,Y
    BEQ ReturnBalanceFrame
    LDX BalanceVramOffset
    CPX #$20
    BCS ReturnBalanceFrame

    LDA $0058,Y
    PHA
    JSR AppendRopePacket
    LDA $0026,Y
    TAY
    PLA
    EOR #$FF
    JSR AppendRopePacket
    LDA #$00
    STA BalancePacketHigh,X
    JMP ReturnBalanceFrame

; A is the signed lift motion. Preserve Y and the stack. On return X
; is the next packet cursor. An out-of-range row leaves the queue intact.
AppendRopePacket:
    PHA
    JSR PrepareBalanceRopeAddress
    BCC @skip
    LDA VramHigh
    STA BalancePacketHigh,X
    LDA VramLow
    STA BalancePacketLow,X
    LDA #$02
    STA BalancePacketLength,X
    PLA
    BMI @blank
    LDA #RopeTileLeft
    STA BalancePacketTiles,X
    LDA #RopeTileRight
    BNE @right
@blank:
    LDA #EmptyBackgroundTile
    STA BalancePacketTiles,X
@right:
    STA BalancePacketTiles+1,X
    JSR ReserveRopePacket
    STX BalanceVramOffset
    RTS
@skip:
    PLA
    RTS

.pad $D5FE,$FF
ReturnBalanceFrame:
    LDX EnemySlot
    RTS

; Fixed entry from native balance logic. A signs the motion and Y
; selects a lift. Return carry set for a drawable row and X at the
; queue cursor. $00/$01 contain the PPU address and $02 the world page.
PrepareBalanceRopeAddress:
    PHA
    LDA $008D,Y
    CLC
    ADC #$08
    LDX $06CC
    BNE @column
    CLC
    ADC #$10
@column:
    TAX
    LDA $0071,Y
    ADC #$00
    STA BalancePage
    TXA
    AND #$F0
    LSR A
    LSR A
    LSR A
    STA VramLow

    LDX PlatformY,Y
    PLA
    BPL @row
    JSR OffsetErasedRopeRow
@row:
    ; Shift the nametable parity and the two high row bits into the
    ; three-bit PPU page index. Keep X on the row for the low byte.
    LDA BalancePage
    LSR A
    TXA
    ROR A
    ASL A
    ROL A
    ROL A
    ROL A
    AND #$07
    ORA #$20
    STA VramHigh

    TXA
    AND #$38
    ASL A
    ASL A
    ADC VramLow
    STA VramLow
    LDX BalanceVramOffset
    LDA PlatformY,Y
    CMP #$E8
    BCS @bottom
    CMP #$30
    RTS
@bottom:
    LDA VramLow
    AND #$BF
    STA VramLow
    RTS

.pad $D659,$FF
