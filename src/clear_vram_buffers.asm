; Reclaimed native fireball-terrain body; all callers now use its replacement.
; Preserve native A/X/Y/P while clearing the selected VRAM queue.
.org $E440
ClearSelectedVRAMBuffer:
    PHP
    CPX #$54
    BNE ClearStatusVRAMBuffer
    STA $6100
    STA $6101
    PLP
    RTS
ClearStatusVRAMBuffer:
    STA $0300,X
    STA $0301,X
    PLP
    RTS
