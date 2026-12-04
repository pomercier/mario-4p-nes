; V59 moved the firebar emitter out of this native-bank region.
; Spring contact and advancement call with bank 6 live and X as the actor
; within the current pair. Keep the timer and launch impulse with the owner.
.org $CE27
WriteSpringImpulse:
    PHP
    BIT $01C8
    BVC NativeWriteImpulse
    PLP
    STA $6270,X
    RTS
NativeWriteImpulse:
    PLP
    STA $06D7,X
    RTS

ReadSpringImpulse:
    PHP
    BIT $01C8
    BVC NativeReadImpulse
    PLP
    LDA $6270,X
    RTS
NativeReadImpulse:
    PLP
    LDA $06D7,X
    RTS

WriteSpringTimer:
    PHP
    BIT $01C8
    BVC NativeWriteTimer
    PLP
    STA $01B4,X
    RTS
NativeWriteTimer:
    PLP
    STA $077C,X
    RTS

ReadSpringTimer:
    PHP
    BIT $01C8
    BVC NativeReadTimer
    PLP
    LDA $01B4,X
    RTS
NativeReadTimer:
    PLP
    LDA $077C,X
    RTS
