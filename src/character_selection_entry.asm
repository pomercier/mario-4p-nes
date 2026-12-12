; Runs from the candidate's menu bank while the native NMI is suspended.
; The selector owns $7E80..$7EBF. The native terrain map remains untouched.
; Only the committed map at $7FFA..$7FFE survives as gameplay state.
.org $8000
SelectionPortCount = $7E80
SelectionReady = $7E81
SelectionTaken = $7E82
SelectionResult = $7E83
SelectionCursor = $7E84
SelectionEdges = $7E88
SelectionHeld = $7E8C
MarkerPort = $15
SelectionMarkers = $7E90 ; 4 rows x 12 tiles

CharacterSelectionEntry:
    BCC @menu
    JMP HideAbsentLifeIcons
@menu:
    SEI
    LDA #$00
    STA $2000
    STA $2001
    STA $F002
    LDA #$10
    STA $2000
    LDA $076F
    CLC
    ADC #$01
    STA SelectionPortCount
    JSR InitCharacterSelection
    JSR FastReadFourScore
    LDX #$03
@held:
    LDA $00,X
    STA SelectionHeld,X
    DEX
    BPL @held
    JSR DrawPreviewScreen
@frame:
    JSR PreparePreviewMarkers
    JSR WaitPreviewVblank
    JSR DrawPreviewMarkers
    LDA #$1E
    STA $2001
    ; Read and process buttons after the bounded VRAM upload. All of the
    ; active scanlines are available for the state machine and next packet.
    JSR FastReadFourScore
    LDX #$03
@edges:
    LDA $00,X
    EOR SelectionHeld,X
    AND $00,X
    STA SelectionEdges,X
    LDA $00,X
    STA SelectionHeld,X
    DEX
    BPL @edges
    JSR UpdateCharacterSelection
    LDA SelectionResult
    BNE @exit
    JMP @frame
@exit:
    CMP #$02
    BNE @bind
@release_chord:
    JSR WaitPreviewVblank
    JSR FastReadFourScore
    LDA $00
    AND #$30
    BNE @release_chord
    LDA #$02
    JMP @finish
@bind:
    ; Store inverse controller mapping and the identity set. Slots that
    ; are not selected point at the zero byte in the routing worker.
    LDX #$03
    LDA #$04
@clear:
    STA $7FFA,X
    DEX
    BPL @clear
    LDX #$00
@assign:
    LDY SelectionCursor,X
    TXA
    STA $7FFA,Y
    INX
    CPX SelectionPortCount
    BCC @assign
    LDA SelectionTaken
    STA $7FFE
    LDX #$03
@last_slot:
    LDA $7FFA,X
    CMP #$04
    BCC @set_mode
    DEX
    BPL @last_slot
@set_mode:
    STX $076F
    JSR BindSelectedPorts
    LDA #$01
@finish:
    PHA
    JSR WaitPreviewVblank
    LDA #$00
    STA $2001
    STA $076E
    STA $2005
    STA $2005
    LDA #$01
    STA $0769
    ; WaitPreviewVblank acknowledged the flag. The bridge restores the
    ; native NMI enable bit with the latch clear, so no nested NMI fires.
    PLA
    RTS

SelectionReadComplete:
    ; Without Four Score, the controller ports return a serial tail
    ; instead of extra pads. Treat extra controller inputs as zero.
    LDA $04
    CMP #$10
    BNE @clear
    LDA $05
    CMP #$20
    BEQ @done
@clear:
    LDA #$00
    STA $02
    STA $03
@done:
    RTS

HideAbsentLifeIcons:
    TXA
    PHA
    TYA
    PHA
    ; Always pin portrait pages while the black intermission is visible.
    LDA #$FE
    STA $D001
    STA $6241
    LDA #$FF
    STA $D003
    STA $6242
    LDX #$03
@slot:
    LDA $7FFA,X
    CMP #$04
    BCS @hide
    CPX #$02
    BCS @extra
    LDA $075A,X
    JMP @alive
@extra:
    LDA $01AC,X
@alive:
    BMI @hide
    LDY $7FFA,X
    LDA LifePortraitY,Y
    LDY LifeIconOam,X
    STA $0200,Y
    STA $0204,Y
    CLC
    ADC #$08
    STA $0208,Y
    STA $020C,Y
    JMP @next
@hide:
    LDY LifeIconOam,X
    LDA #$F8
    STA $0200,Y
    STA $0204,Y
    STA $0208,Y
    STA $020C,Y
@next:
    DEX
    BPL @slot
    PLA
    TAY
    PLA
    TAX
    LDA #$00
    RTS

LifeIconOam:
    .db $14,$34,$54,$64
LifePortraitY:
    .db $68,$88,$A8,$C8
