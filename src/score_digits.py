"""Generate the exact six-digit decimal score update without indexed loops."""


def assembly(resident_coins=False):
    lines = [
        '; Bank 1, mapped at $C000. Exact native $8D88 semantics.',
        '; Keep digit order and carry/borrow writes into the preceding modifier.',
        '.org $D400',
        'FastScoreDigits:',
        *(['JMP $D690', '.db $EA,$EA,$EA,$EA'] if resident_coins
          else ['LDA $E2', 'BNE ScoreDigitsUpdate', 'JMP ScoreDigitsClear']),
        'ScoreDigitsUpdate:',
    ]
    for index in range(5, -1, -1):
        lines += [
            f'LDA ${0x0134 + index:04X}',
            'CLC',
            'ADC $07D7,Y',
            f'BMI ScoreDigitsBorrow{index}',
            'CMP #$0A',
            f'BCS ScoreDigitsCarry{index}',
            f'ScoreDigitsStore{index}:',
            'STA $07D7,Y',
            'DEY',
        ]
    lines += ['ScoreDigitsClear:', 'LDA #$00']
    for address in range(0x0139, 0x0132, -1):
        lines += [f'STA ${address:04X}']
    lines += ['LDX #$FF', 'RTS']
    for index in range(5, -1, -1):
        lines += [
            f'ScoreDigitsBorrow{index}:',
            f'DEC ${0x0133 + index:04X}',
            'LDA #$09',
            f'JMP ScoreDigitsStore{index}',
            f'ScoreDigitsCarry{index}:',
            'SEC',
            'SBC #$0A',
            f'INC ${0x0133 + index:04X}',
            f'JMP ScoreDigitsStore{index}',
        ]
    lines += ['ScoreDigits_End:']
    return '\n'.join(lines) + '\n'


WRAM_COIN_DIGITS = 0x6370


def resident_coin_dispatch(update, clear, direct_coin=False):
    # The two coin counters share the decimal worker with scores and time.
    # Move only the four coin digits during an award. The native worker
    # retains its full carry behavior across the six-digit input.
    lines = ['.org $D690', 'LDA $E2', 'BEQ Clear',
             'CPY #$17', 'BEQ Coin', 'CPY #$1D', 'BNE Native',
             'Coin:', 'LDA $01C8', 'CMP #$44', 'BCC Native',
             *([f'JMP ${WRAM_COIN_DIGITS:04X}'] if direct_coin else
               ['TYA', 'PHA', 'JSR ExchangeCoinDigits']),
             'CoinExchangeFallback:',
             'PLA', 'TAY',
             f'JSR ${update:04X}', 'PHP', 'PHA', 'TYA', 'PHA',
             'JSR ExchangeCoinDigits', 'PLA', 'TAY', 'PLA', 'PLP', 'RTS',
             'Native:', f'JMP ${update:04X}', 'Clear:', f'JMP ${clear:04X}',
             'ExchangeCoinDigits:']
    for offset, native in enumerate((0x07ED, 0x07EE, 0x07F3, 0x07F4)):
        extra = 0x6200 + offset
        lines += [f'LDA ${native:04X}', f'LDY ${extra:04X}',
                  f'STA ${extra:04X}', f'STY ${native:04X}']
    return '\n'.join(lines + ['RTS', ''])


def fast_resident_coin_digits(fallback, exchange):
    """Increment one physical units digit with the exact native decimal output.

    The ordinary decimal worker handles carries and all other modifiers.
    The four native high digits may be left untouched only if each is decimal.
    """
    return f"""    .pad ${WRAM_COIN_DIGITS:04X}, $EA
    TYA
    PHA
    LDX #$00
    CPY #$17
    BEQ CoinCheckModifier
    LDX #$02
CoinCheckModifier:
    LDA $0134
    ORA $0135
    ORA $0136
    ORA $0137
    ORA $0138
    BNE CoinGeneralDigits
    LDA $0139
    CMP #$01
    BNE CoinGeneralDigits
    LDA $6201,X
    CMP #$09
    BCS CoinGeneralDigits
    LDA $6200,X
    CMP #$0A
    BCS CoinGeneralDigits
    DEY
    DEY
    LDA $07D7,Y
    DEY
    ORA $07D7,Y
    DEY
    ORA $07D7,Y
    DEY
    ORA $07D7,Y
    CMP #$0A
    BCS CoinGeneralDigits
    INC $6201,X
    LDA #$00
    STA $0139
    STA $0133
    DEY
    PLA
    LDA #$00
    CLV
    CLC
    LDX #$FF
    RTS
CoinGeneralDigits:
    PLA
    TAY
    PHA
    JSR ${exchange:04X}
    JMP ${fallback:04X}
"""


if __name__ == '__main__':
    print(assembly(), end='')
