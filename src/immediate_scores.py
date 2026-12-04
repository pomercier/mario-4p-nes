"""Keep scores in physical order except during an immediate pair-B award."""

WRAM_EXCHANGE = 0x6300
DIRECT_SCORE_HUD = 0x62CF
WRAM_SCORE_READ = 0x6340


def assembly(swap_entry, settle_pending_rewards=False, unroll_exchange=False, direct_award=False):
    source = '''.org $C800
AwardPhysicalScore:
    PHP
    LDA $623D
    BNE AwardNativeScore
    LDA $01C8
    CMP #$44
    BCC AwardNativeScore
    PLP
    JSR ExchangeImmediateScore
    JSR AwardScoreAndHUD
    PHA
    TYA
    PHA
    JSR ExchangeImmediateScore
    PLA
    TAY
    PLA
    LDX $0B
    RTS
AwardNativeScore:
    PLP
AwardScoreAndHUD:
    LDX $EE
    LDY $BBC5,X
    JSR $D400
    JMP $BBFB
ExchangeImmediateScore:
'''
    if direct_award:
        source = source.replace(
            """    JSR ExchangeImmediateScore
    JSR AwardScoreAndHUD
    PHA
    TYA
    PHA
    JSR ExchangeImmediateScore
    PLA
    TAY
    PLA
    LDX $0B
    RTS""",
            f"""    LDX $EE
    LDY $BBC5,X
    JSR ${WRAM_EXCHANGE:04X}
    INC ${DIRECT_SCORE_HUD:04X}
    JSR $BBFB
    DEC ${DIRECT_SCORE_HUD:04X}
    LDX $0B
    RTS""",
        )
    if direct_award:
        source = source.removesuffix("ExchangeImmediateScore:\n")
    elif unroll_exchange:
        source += f'    JMP ${WRAM_EXCHANGE:04X}\n'
    else:
        source += '''\
    LDX #$0B
ImmediateScoreByte:
    LDA $07DD,X
    TAY
    LDA $07CB,X
    STA $07DD,X
    TYA
    STA $07CB,X
    DEX
    BPL ImmediateScoreByte
    RTS
'''
    if settle_pending_rewards:
        source += '''.org $C840
; A is the physical owner and Y is the native floating score command.
; The area is being cleared, so only commit the digits. The next area
; draws the HUD from those digits.
AwardPendingScore:
    PHA
    LDA $8312,Y
    PHA
    LSR A
    LSR A
    LSR A
    LSR A
    TAX
    PLA
    AND #$0F
    STA $0134,X
    PLA
    CMP #$02
    BCC AwardPendingNativeScore
    AND #$01
    PHA
    JSR ExchangeImmediateScore
    PLA
    TAX
    LDY $BBC5,X
    JSR $D400
    JMP ExchangeImmediateScore
AwardPendingNativeScore:
    TAX
    LDY $BBC5,X
    JMP $D400
'''
        if direct_award:
            source = source.replace(
                """    AND #$01
    PHA
    JSR ExchangeImmediateScore
    PLA
    TAX
    LDY $BBC5,X
    JSR $D400
    JMP ExchangeImmediateScore""",
                f"""    AND #$01
    TAX
    LDY $BBC5,X
    JMP ${WRAM_EXCHANGE:04X}""",
            )
    return source


def wram_exchange_assembly():
    """Exchange all digits, preserving the indexed loop's return registers."""
    source = f'.org ${WRAM_EXCHANGE:04X}\n'
    for offset in range(11, -1, -1):
        native, physical = 0x07DD + offset, 0x07CB + offset
        source += (
            f"    LDY ${native:04X}\n"
            f"    LDA ${physical:04X}\n"
            f"    STA ${native:04X}\n"
            f"    STY ${physical:04X}\n"
        )
    return source + '    TYA\n    LDX #$FF\n    RTS\n'


def wram_physical_award_assembly(status_end, pad_end=True):
    """Apply the same six-digit carry/borrow to the resident score bank."""
    return f""".org ${WRAM_EXCHANGE:04X}
    LDA $E2
    BEQ ScoreClear
    LDX #$05
ScoreDigit:
    LDA $0134,X
    CLC
    ADC $07C5,Y
    BMI ScoreBorrow
    CMP #$0A
    BCC ScoreStore
    SBC #$0A
    INC $0133,X
ScoreStore:
    STA $07C5,Y
    DEY
    DEX
    BPL ScoreDigit
ScoreClear:
    LDA #$00
    STA $0133
    STA $0134
    STA $0135
    STA $0136
    STA $0137
    STA $0138
    STA $0139
    LDX #$FF
    RTS
ScoreBorrow:
    DEC $0133,X
    LDA #$09
    BNE ScoreStore
    .pad ${WRAM_SCORE_READ:04X}, $EA
    PHP
    LDA ${DIRECT_SCORE_HUD:04X}
    BEQ ScoreNative
    CPY #$06
    BCC ScoreNative
    CPY #$12
    BCS ScoreNative
    PLP
ScoreResidentDigit:
    LDA $07C5,Y
    STA $0304,X
    INX
    INY
    DEC $03
    BNE ScoreResidentDigit
    JMP ${status_end:04X}
ScoreNative:
    PLP
ScoreNativeDigit:
    LDA $07D7,Y
    STA $0304,X
    INX
    INY
    DEC $03
    BNE ScoreNativeDigit
    JMP ${status_end:04X}
""" + (f"    .pad ${WRAM_EXCHANGE+148:04X}, $EA\n" if pad_end else "")
