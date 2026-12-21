; Cold room transitions run in a dedicated secondary PRG bank. Both actor
; pairs share the vine object list and room selector, but retain their own
; entrance state and lives. No room work is added to the normal frame path.
.org $C000

SpawnSharedVine:
    LDA $0398
    BNE @done
    ; Native entrance coordinates and the primary vine slot ($05).
    LDX #$00
    JSR $BD86
    LDA #$F0
    STA $CF
    LDX #$05
    LDY #$00
    JSR $B8E9
@done:
    RTS

FinishSharedEntrance:
    LDA $0758
    CMP #$08
    BEQ @vine
    ; Unchanged native entrance tail for pipes and ordinary entrances.
    LDA #$00
    STA $0716
    LDA $0461
    BEQ @clear_native
    TXA
    BNE @done
@clear_native:
    STA $0758
    STA $0752
    STA $0753
@done:
    RTS
@vine:
    ; Both identity pairs are examined in the current swap context. A
    ; ready actor must not clear the shared selector while another climbs.
    LDY #$01
@check:
    LDA $075A,Y
    BMI @extra
    LDA $000C,Y
    CMP #$08
    BNE @done
@extra:
    LDA $01AE,Y
    BMI @next
    LDA $0170,Y
    CMP #$08
    BNE @done
@next:
    DEY
    BPL @check
    LDA #$00
    STA $0716
    STA $0758
    STA $0752
    STA $0753
    STA $01AC
    STA $01AD
    RTS

SelectSharedRoomExit:
    LDA $0758
    CMP #$08
    BEQ @vine
    ; Cloud bonus pit exit ($0743 != 0, timer not expired): wait until every
    ; living actor across both identity pairs has exited the bottom (YPage >= 4),
    ; then set all four entrance slots to fall-from-sky ($03) and reload.
    LDA $0759
    BNE @non_cloud
    LDA $0743
    BEQ @non_cloud
    LDY #$01
@pit_check:
    LDA $075A,Y
    BMI @pit_extra
    LDA $00A7,Y
    CMP #$04
    BCC @done
@pit_extra:
    LDA $01AE,Y
    BMI @pit_next
    LDA $0180,Y
    CMP #$04
    BCC @done
@pit_next:
    DEY
    BPL @pit_check
    LDA #$00
    STA $0758
    LDY #$03
    STY $01AC
    STY $01AD
    JMP $B0DD
@non_cloud:
    ; The native pit-room and other non-vine routes are preserved.
    LDA $0461
    BEQ @regular_exit
    LDA #$08
    CMP $0C
    BNE @check_walk
    CMP $0D
    BEQ @wait_pair
@check_walk:
    LDA #$01
    CMP $0C
    BNE @done
    CMP $0D
    BNE @done
    LDA #$08
    STA $0758
@regular_exit:
    LDY #$02
    JMP $B0DD
@wait_pair:
    LDA $A7
    AND $A8
    CMP #$04
    BCC @done
    LDA #$00
    STA $0758
    LDA #$03
    STA $0752,X
    JMP $B0E3
@done:
    RTS
@vine:
    ; A single room change waits until every living actor has reached the
    ; upper exit. The native caller stops that actor at the threshold.
    LDY #$01
@check:
    LDA $075A,Y
    BMI @extra
    LDA $000C,Y
    CMP #$01
    BNE @done
    LDA $00A7,Y
    BNE @done
    LDA $00C3,Y
    CMP #$E4
    BCS @done
@extra:
    LDA $01AE,Y
    BMI @next
    LDA $0170,Y
    CMP #$01
    BNE @done
    LDA $0180,Y
    BNE @done
    LDA $0182,Y
    CMP #$E4
    BCS @done
@next:
    DEY
    BPL @check
    LDY #$02
    STY $01AC
    STY $01AD
    JMP $B0DD
