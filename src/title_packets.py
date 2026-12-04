"""Compose the four-player title from the original background and credits."""

ORIGINAL_TITLE_START = 0x1EC0
TITLE_PRG_START = 0x0F00
# The terminator also serves as the insertion point used by historical builds
# to display their development version.
TITLE_PRG_END = 0x1079
CREDIT_NAME = 'pomercier'
CREDIT_ALPHABET = 'pomerci'
CREDIT_FIRST_TILE = 0xF0
CREDIT_SYMBOL_TILE = 0xF7
AMPERSAND_TILE = 0xFF


def original_packets(chr_data):
    start = ORIGINAL_TITLE_START
    while start < len(chr_data) and chr_data[start]:
        address = int.from_bytes(chr_data[start:start + 2], 'big')
        flags = chr_data[start + 2]
        size = 1 if flags & 0x40 else flags & 0x3F
        end = start + 3 + size
        yield address, chr_data[start:end]
        start = end


def literal(address, tiles):
    return address.to_bytes(2, 'big') + bytes((len(tiles),)) + bytes(tiles)


def title_text(text):
    return [0x24 if char == ' ' else int(char, 36) for char in text]


def credit_glyphs(chr_data):
    """Build the project credit's lowercase glyphs from the native font."""
    def glyph(char):
        first = (0x100 + int(char, 36)) * 16
        return chr_data[first:first + 8]

    def lowercase(rows):
        return bytes((0, 0, *rows)).ljust(8, b'\x00')

    a, m, o, p, r, one = (glyph(char) for char in 'AMOPR1')
    left_stem = p[5]
    bowl = (o[0], o[1], o[2], o[3], o[6])
    # Retain the bowls and stroke weight from the uppercase glyphs. The
    # p keeps its descender, and the i reuses the numeral's narrow stem.
    letters = (
        lowercase((*p[:3], *p[4:7])),
        lowercase(bowl),
        lowercase((m[1] & ~0x02, m[4], m[4], m[4], m[6])),
        lowercase((bowl[0], bowl[1], a[4], left_stem, bowl[4])),
        lowercase((r[0] & ~0x20, r[1] | 0x20, left_stem, left_stem, left_stem)),
        lowercase((bowl[0], bowl[1], left_stem, bowl[3], bowl[4])),
        bytes((one[0], 0, *one[1:5], one[6], 0)),
    )
    first = (0x100 + 0xCF) * 16
    copyright_letter = bytearray(chr_data[first:first + 8])
    for row in (3, 4):
        bits = f'{copyright_letter[row]:08b}'
        copyright_letter[row] = int(bits[::-1], 2)
    return b''.join(bytes(rows) + bytes(8) for rows in (*letters, copyright_letter))


def ampersand_glyph():
    """Rasterize a narrow ampersand in the title's 8×8 cell."""
    strokes = (
        # Upper loop, bowl and the rising right-hand arm.
        ((2, 3), (2, 1), (3, 0), (4, 0), (5, 1), (5, 2), (4, 3), (2, 3)),
        ((2, 3), (1, 4), (1, 5), (2, 6), (4, 6), (6, 4)),
        # The descending stroke crosses the arm and ends at the baseline.
        ((4, 4), (6, 6)),
    )
    rows = bytearray(8)
    for stroke in strokes:
        for (left, top), (right, bottom) in zip(stroke, stroke[1:]):
            length = max(abs(right - left), abs(bottom - top))
            for step in range(length + 1):
                x = left + step * (right - left) // length
                y = top + step * (bottom - top) // length
                rows[y] |= 0x80 >> x
    return rows + bytes(8)


def compose(chr_data):
    # Keep the original logo, Nintendo credit and high score label. Replace
    # the original two menu rows with one row for each supported player count.
    packets = [packet for address, packet in original_packets(chr_data)
               if address not in (0x224B, 0x228B)]
    # Palette attributes cover the copyright line and leave the menu text
    # in the adjacent palette. Clear the row before placing the project credit.
    packets.extend((
        literal(0x23E0, (0x55, 0x55, 0x95, 0xA5, 0xA5, 0xA5, 0xA5, 0xA5)),
        literal(0x23EE, (0xAA,)),
        bytes((0x22, 0x00, 0x60, 0x24)),
        literal(0x220D, (CREDIT_SYMBOL_TILE, *title_text('2026 '),
                         *(CREDIT_FIRST_TILE + CREDIT_ALPHABET.index(char)
                           for char in CREDIT_NAME))),
    ))
    for count in range(1, 5):
        label = 'PLAYER' if count == 1 else 'PLAYERS'
        packets.append(literal(0x224B + (count - 1) * 32,
                               title_text(f'{count} {label} GAME')))
    return b''.join(packets) + b'\x00'
