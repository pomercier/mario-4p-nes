"""Keep collision rectangles at fixed physical addresses for both player pairs."""

NATIVE_BOX_START = 0x04A0
EXTRA_BOX_START = 0x04F4
LEGACY_MIRROR_START = 0x01D0
BOX_BYTES = 8
SELECTOR = 0x6278
WRITER = 0xD886


def selector_stores():
    # The opposite-player query uses the overlapping reverse view at +1.
    return (f'    STY ${SELECTOR:04X}\n'
            f'    STA ${SELECTOR + 1:04X}\n'
            f'    STY ${SELECTOR + 2:04X}\n')


def reset_selectors():
    return '    LDY #$00\n    LDA #$04\n' + selector_stores()


def native_box_dest(address):
    if LEGACY_MIRROR_START <= address < LEGACY_MIRROR_START + BOX_BYTES:
        return EXTRA_BOX_START + address - LEGACY_MIRROR_START
    return address


def update_selectors():
    first = EXTRA_BOX_START - NATIVE_BOX_START
    return ('    BIT $01C8\n'
            '    BVC NativeBoxSelectors\n'
            f'    LDY #${first:02X}\n'
            f'    LDA #${first + 4:02X}\n'
            '    BNE StoreBoxSelectors\n'
            'NativeBoxSelectors:\n'
            '    LDY #$00\n'
            '    LDA #$04\n'
            'StoreBoxSelectors:\n'
            + selector_stores())


def writer_assembly():
    # Exact E51A prelude for a player. Enemies keep using the native entry
    # and its immutable object-offset table.
    return (f'.org ${WRITER:04X}\n'
            '    STX $00\n'
            '    LDA $03B8\n'
            '    STA $02\n'
            '    LDA $03AD\n'
            '    STA $01\n'
            f'    LDA ${SELECTOR:04X},X\n'
            '    TAY\n'
            '    JMP $E529\n')
