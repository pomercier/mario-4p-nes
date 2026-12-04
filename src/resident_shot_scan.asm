; Cache the original eligibility tests for the resident projectile pass.
; Every hit invalidates the cache before the native reaction and completes
; the current scan through the original descending loop.
.org $C925
ShotScanValid = $628A
ShotScanCursor = $628B
ShotScanSlots = $628C

ScanResidentShot:
    LDA ShotState,X
    BEQ CachedScanDone
    BMI CachedScanDone
    LDY $FDE8,X
    STY $06
    LDA ShotScanValid
    BPL CachedScanStart
    JSR PrepareShotScan
CachedScanStart:
    LDX #$00
    STX ShotScanCursor
CachedScanNext:
    LDA ShotScanSlots,X
    BMI CachedScanEnd
    TAX
    STX $01
    LDA $FDE2,X
    TAX
    JSR $E5A3
    BCS CachedScanHit
    LDY $06
    INC ShotScanCursor
    LDX ShotScanCursor
    JMP CachedScanNext
CachedScanHit:
    LDA #$FF
    STA ShotScanValid
    LDX $0B
    LDA #$80
    STA ShotState,X
    LDX $01
    LDA $EE
    STA $0157,X
    JSR ResidentEnemyHitEntry
    JMP RestoreCursor
CachedScanEnd:
    LDX #$FF
    STX $01
CachedScanDone:
    LDX $0B
    RTS

PrepareShotScan:
    LDY #$00
    LDX #$04
PrepareShotSlot:
    LDA $0F,X
    BEQ PrepareNextSlot
    LDA $26,X
    AND #$20
    BNE PrepareNextSlot
    LDA $16,X
    CMP #$24
    BCC PrepareGoomba
    CMP #$2B
    BCC PrepareNextSlot
PrepareGoomba:
    CMP #$06
    BNE PrepareVisible
    LDA $26,X
    CMP #$02
    BCS PrepareNextSlot
PrepareVisible:
    LDA $03D9,X
    BNE PrepareNextSlot
    TXA
    STA ShotScanSlots,Y
    INY
PrepareNextSlot:
    DEX
    BPL PrepareShotSlot
    TXA
    STA ShotScanSlots,Y
    INX
    STX ShotScanValid
    LDY $06
    RTS
