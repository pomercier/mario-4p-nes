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
.if RESIDENT_PREVIOUS_ACTIONS
    LDA $0151
    PHA
    LDA $0152
    PHA
    JSR $AD70
    JMP $CD5D
.else
    JSR $AD70
    LDX #$01
@fix_extra_pal:
    LDA $079A,X
    BNE @next_extra_pal
    LDA $A7,X
    CMP #$02
    BCS @next_extra_pal
    LDA $03C3,X
    AND #$FC
    ORA #$02
    STA $03C3,X
@next_extra_pal:
    DEX
    BPL @fix_extra_pal
    RTS
.pad $C469,$EA
NativeStarService:
    JSR $C000
    JSR PostDrawExtraPair
    JSR $C000
    LDA #$06
    STA $C000
    RTS
.pad $C478,$EA
CustomPaletteAttr:
    LDA $0C,X
    CMP #$0C
    BEQ @keep
    LDA $04
    AND #$FC
    ORA #$02
    STA $04
@keep:
    RTS
.endif
.endif
