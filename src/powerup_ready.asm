; Match BC56: no drawing/bounding box/collision before emergence state six.
; A is the enemy type. C=1 only for a shared powerup with a valid hitbox.
.org $D95D
SharedPowerupReady:
    CMP #$2E
    BNE SharedPowerupNotReady
    LDA $2B
    CMP #$06
    RTS
SharedPowerupNotReady:
.if EXTRA_SPRING_CONTACTS
    JMP $81A3
.else
    CLC
    RTS
.endif
