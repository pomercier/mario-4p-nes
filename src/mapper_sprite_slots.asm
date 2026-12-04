; Fixed-bank sprite and hitbox slot metadata.
.pad $FDDB,$FF
    ; Preserve the unused boundary byte outside the installed engine.
    ; The last executable entry in the reservation returns before it.
    .db $07
    RTS
    .db 0, 0

NativeActorPartners:
    .db 1
NativeObjectBoxOffsets:
    ; Slot 0 follows slot 1 in the partner table and shares this zero.
    .db 0
    .rept 20
        .db ($ - NativeObjectBoxOffsets) * 4
    .endr

.if $ != $FDF5
    .error "Native object slot metadata exceeds its mapper span"
.endif
