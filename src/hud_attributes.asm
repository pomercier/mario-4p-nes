; Bank 4: reclaim the replaced native palette writer's unreachable body.
; Keep $8495 (a shared VRAM-length epilogue) intact.
.org $8470
ProtectExtraHUDAttributes:
    LDA $03F9,X
    CPX #$00
    BNE ExtraHUDAttributesDone
    ; X is zero on this path. Use it for the guards so A keeps the native
    ; lower-world attribute nibbles and Y keeps the VRAM queue position.
    LDX $076F
    CPX #$02
    BCC ExtraHUDAttributesRestoreX
    LDX $E2
    DEX
    BNE ExtraHUDAttributesRestoreX
    AND #$F0
    ORA #$0A
    ; Columns 10/11 share one 16x16 quadrant. Keep the blank at column10
    ; and the coin at column11 on native yellow palette3, text on palette2.
    LDX $01
    CPX #$CA
    BNE ExtraHUDAttributesRestoreX
    ORA #$04
ExtraHUDAttributesRestoreX:
    LDX #$00
ExtraHUDAttributesDone:
    RTS
