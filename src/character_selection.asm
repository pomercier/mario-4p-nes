; Character-selection state machine. The caller owns memory placement and
; samples the four native rising-edge bytes before calling UpdateCharacterSelection.
; SelectionCursor and SelectionEdges are four-byte arrays in port order.
; SelectionReady stores confirmed ports; SelectionTaken stores identities.
; On return SelectionResult is 0 (stay), 1 (start), or 2 (return to title).
; SelectionPortCount is 1..4. Init and Update clobber A, X and Y.

InitCharacterSelection:
    LDA #$00
    STA SelectionReady
    STA SelectionTaken
    STA SelectionResult
    LDX #$03
@port:
    TXA
    STA SelectionCursor,X
    DEX
    BPL @port
    RTS

UpdateCharacterSelection:
    ; Release locks before accepting any new reservations. Inactive ports
    ; are ignored even when a Four Score is available.
    LDA #$00
    STA SelectionResult
    ; Select is inert on its own. Only a fresh Start+Select chord on P1
    ; returns to the title, even when selections have been confirmed.
    LDA SelectionHeld
    AND #$30
    CMP #$30
    BNE @begin
    LDA SelectionEdges
    AND #$30
    BEQ @begin
    LDA #$02
    STA SelectionResult
    RTS
@begin:
    LDX #$00
@release:
    LDA SelectionEdges,X
    AND #$40
    BEQ @next_release
    LDA SelectionBit,X
    AND SelectionReady
    BEQ @next_release
    LDA SelectionBit,X
    EOR #$FF
    AND SelectionReady
    STA SelectionReady
    LDY SelectionCursor,X
    LDA SelectionBit,Y
    EOR #$FF
    AND SelectionTaken
    STA SelectionTaken
@next_release:
    INX
    CPX SelectionPortCount
    BCC @release

    LDX #$00
@select:
    LDA SelectionBit,X
    AND SelectionReady
    BNE @next_select
    LDA SelectionEdges,X
    AND #$40
    BNE @next_select
    LDA SelectionEdges,X
    AND #$0C
    CMP #$08
    BEQ @up
    CMP #$04
    BNE @confirm
    INC SelectionCursor,X
    JMP @wrap
@up:
    DEC SelectionCursor,X
@wrap:
    LDA SelectionCursor,X
    AND #$03
    STA SelectionCursor,X
@confirm:
    LDA SelectionEdges,X
    BPL @next_select
    LDY SelectionCursor,X
    LDA SelectionBit,Y
    BIT SelectionTaken
    BNE @next_select
    ORA SelectionTaken
    STA SelectionTaken
    LDA SelectionBit,X
    ORA SelectionReady
    STA SelectionReady
@next_select:
    INX
    CPX SelectionPortCount
    BCC @select

    LDA SelectionReady
    CMP SelectionAllReady-1,X
    BNE @done
@start:
    DEX
    LDA SelectionEdges,X
    AND #$10
    BNE @start_game
    CPX #$00
    BNE @start
@done:
    RTS
@start_game:
    LDA #$01
    STA SelectionResult
    RTS

SelectionBit:
    .db $01,$02,$04,$08
SelectionAllReady:
    .db $01,$03,$07,$0F
