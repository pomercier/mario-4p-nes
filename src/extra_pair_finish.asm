; Bank 1 remains mapped through drawing, the native post-draw service,
; and context restoration. The first pair still owns the palette refresh.
.org $C427
DrawExtraPair:
    LDA $01C8
    CMP #$44
    BCC SharedDraw
    LDA $E2
    CMP #$01
    BNE SharedDraw
    ; A task of five initiates the shared castle walk. If none of the
    ; four task bytes contains bit two, the native broadcast is inert.
    LDA $0C
    ORA $0D
    ORA $0170
    ORA $0171
    AND #$04
    BEQ DrawActors
    JSR $DE9A
DrawActors:
    JMP $F0D9
SharedDraw:
    JMP $DA80

.if BATCH_EXTRA_PLAYER_SERVICE
.org $C44B
PostDrawExtraPair:
    LDA $079A
    ORA $079B
    BNE NativeExtraService
    LDA $A7
    ORA $A8
    CMP #$02
    BCS NativeExtraService
    ; In the normal vertical pages without a star, the native worker
    ; restores player palette bits and publishes the prior A/B buttons.
    LDA $03C4
    AND #$FC
    ORA #$01
    STA $03C4
    LDA $E1
    AND #$C0
    STA PreviousExtraActions+1
    LDA $03C3
    AND #$FC
    STA $03C3
    LDA $E0
    AND #$C0
    STA PreviousExtraActions
    LDA #$00
    STA $E1
    STA $E0
    LDX #$FF
    RTS
NativeExtraService:
.if RESIDENT_PREVIOUS_ACTIONS
    ; The native star service writes both previous-button bytes. Preserve the
    ; first pair's physical records while using the native fallback.
    LDA $0151
    PHA
    LDA $0152
    PHA
    JSR $AD70
    JMP $CD5D
.else
    JMP $AD70
.endif
.endif
