"""Build the banked per-player air motion routines from the original PRG."""

AIR_MOTION_SPAN = (0xB39A, 0xB4AD, 0x175)
NATIVE_END = 0xB624
AIR_CONTROL_SPAN = (0xB243, 0xB366, 0xCA)
GROUND_DIRECTION_SPAN = (0xB237, 0xB3AE, AIR_CONTROL_SPAN[0] - 0xB237)
NATIVE_CONTROL_END = 0xB423
CAMERA_ENTRY_SPAN = (0xAE3F, 0xAFF8, 0x39)

# Each actor owns an entry in these arrays. Sites are instruction addresses
# in the original single-actor program.
PLAYER_FIELDS = (
    (0x00E0, (0xB534, 0xB53A, 0xB59E)),
    (0x000C, (0xB564,)), (0x0024, (0xB4B9, 0xB520)),
    (0x013A, (0xB57F, 0xB5BA)), (0x001C, (0xB536, 0xB581, 0xB5A7, 0xB5BC)),
    (0x003D, (0xB5C0, 0xB5D3, 0xB5E8, 0xB5ED, 0xB5F7, 0xB606, 0xB60B, 0xB615)),
    (0x0056, (0xB4F9, 0xB50C)), (0x00A7, (0xB4AD,)), (0x00C3, (0xB4B2, 0xB504)),
    (0x0439, (0xB4F3,)), (0x0459, (0xB561, 0xB60D, 0xB612)),
    (0x045F, (0xB56F, 0xB5EF, 0xB5F4)), (0x047E, (0xB5CC,)),
    (0x06F9, (0xB4BB, 0xB524, 0xB54D, 0xB591, 0xB5B3, 0xB620)),
    (0x06FB, (0xB57C, 0xB588, 0xB5EA, 0xB608)),
    (0x06FD, (0xB577, 0xB585, 0xB5E2, 0xB600)),
    (0x06F4, (0xB548, 0xB5AD)), (0x014F, (0xB4D7, 0xB4FB)),
    (0x0701, (0xB5C2, 0xB5DE, 0xB5E5, 0xB5FC, 0xB603)),
    (0x0703, (0xB4AF,)), (0x0705, (0xB4B4,)),
    (0x0707, (0xB4E7,)), (0x0709, (0xB4ED,)), (0x06C7, (0xB5C8,)),
    (0x00E5, (0xB513,)), (0x0776, (0xB540, 0xB55B)),
)
ROM_LINKS = (
    (0xB4E5, 0xB30E), (0xB4EB, 0xB315), (0xB4F1, 0xB323), (0xB4F7, 0xB31C),
    (0xB557, 0xB44A), (0xB55F, 0xB32A), (0xB56D, 0xB32D), (0xB575, 0xB331),
    (0xB5B1, 0xB4B2), (0xB5C6, 0xB479), (0xB5FA, 0xB50B),
)
BRANCH_OFFSETS = (
    (0xB4FF, -1), (0xB509, -2), (0xB52A, 1), (0xB52C, 1),
    (0xB532, 2), (0xB597, -1), (0xB5A4, 1), (0xB5B9, 1),
)
CONTROL_FIELDS = (
    (0x0709, (0xB36D, 0xB38D)), (0x0707, (0xB370, 0xB390, 0xB3A3, 0xB3C1)),
    (0x0056, (0xB376, 0xB3DB)), (0x00E0, (0xB37A, 0xB3A6, 0xB3AC, 0xB3EC, 0xB419)),
    (0x0151, (0xB37E,)), (0x0705, (0xB382,)),
    (0x00C3, (0xB386, 0xB39B, 0xB3E2, 0xB3E4)), (0x014F, (0xB393,)),
    (0x013A, (0xB3AA, 0xB41D)), (0x000C, (0xB3B9,)),
    (0x0419, (0xB3CF, 0xB3D6)), (0x0439, (0xB3D3,)),
    (0x00A7, (0xB3E6, 0xB3EA)), (0x047E, (0xB3EE,)),
    (0x077F, (0xB3F3, 0xB420)),
    (0x008B, (0xB40A, 0xB410)), (0x006F, (0xB412, 0xB417)),
)
CONTROL_LINKS = (
    (0xB367, 0xBF38), (0xB374, 0xB28F), (0xB389, 0x0724), (0xB399, 0xB47C),
    (0xB3B1, 0xB4B9), (0xB3B4, 0xBF38), (0xB3C5, 0xBF7B),
)
CONTROL_BRANCH_OFFSETS = (
    (0xB379, 1), (0xB397, 3), (0xB3A9, 1), (0xB3F2, 3), (0xB3F7, 3),
)

# Opcode length and indexed addressing variants for the operations in the
# native air movement program.
INDEXED_OPCODES = {
    # Native, original size, zero-page X, absolute X.
    0x0E: (3, 0x16, 0x1E),   # ASL
    0x25: (2, 0x35, 0x3D),   # AND
    0x2D: (3, 0x35, 0x3D),   # AND
    0x2E: (3, 0x36, 0x3E),   # ROL
    0x65: (2, 0x75, 0x7D),   # ADC
    0x6D: (3, 0x75, 0x7D),   # ADC
    0x85: (2, 0x95, 0x9D),   # STA
    0x8D: (3, 0x95, 0x9D),   # STA
    0xA4: (2, 0xB4, 0xBC),   # LDY
    0xA5: (2, 0xB5, 0xBD),   # LDA
    0xAC: (3, 0xB4, 0xBC),   # LDY
    0xAD: (3, 0xB5, 0xBD),   # LDA
    0xC5: (2, 0xD5, 0xDD),   # CMP
    0xCD: (3, 0xD5, 0xDD),   # CMP
    0xE5: (2, 0xF5, 0xFD),   # SBC
    0xED: (3, 0xF5, 0xFD),   # SBC
}


def link_block(prg, span, native_end, player_fields, rom_links, branch_offsets, edits):
    _, origin, size = span
    code = bytearray(prg[origin - 0x8000:native_end - 0x8000])
    for reference, address in rom_links:
        offset = reference - origin
        code[offset:offset + 2] = address.to_bytes(2, 'little')
    for reference, adjustment in branch_offsets:
        code[reference - origin] += adjustment
    edits = list(edits)
    for field, sites in player_fields:
        for address in sites:
            native_size, zeropage, absolute = INDEXED_OPCODES[code[address - origin]]
            if field < 0x100:
                instruction = bytes((zeropage, field))
            else:
                instruction = bytes((absolute,)) + field.to_bytes(2, 'little')
            edits.append((address, native_size, instruction))
    for address, length, new in sorted(edits, reverse=True):
        offset = address - origin
        code[offset:offset + length] = new
    if len(code) != size:
        raise ValueError("Air movement program does not fill its mapper reservation")
    return code


def link_air_motion(prg):
    """Relocate the branch targets, indexed motion state and controller input."""
    return link_block(prg, AIR_MOTION_SPAN, NATIVE_END, PLAYER_FIELDS,
                      (*ROM_LINKS, (0xB4D5, 0x0724), (0xB4DF, 0x0476)), BRANCH_OFFSETS, (
        (0xB50E, 3, bytes((0xF0, 0xB407 - (0xB3FB + 2)))),
        (0xB516, 2, bytes((0xD0, 0xB405 - (0xB401 + 2)))),
        (0xB52E, 3, bytes((0xA5, 0x0A))),  # Global area type.
        (0xB536, 0, bytes((0x29, 0x03))),  # Use the physical left/right buttons.
        (0xB5CF, 2, b''),                 # AND already set the zero flag.
    ))


def link_air_control(prg):
    """Adapt the landing, swimming and air-steering paths to the active actor."""
    directions = tuple((pc, 0, bytes((0x29, 0x03)))
                       for pc in (0xB3A8, 0xB3AE, 0xB3EE, 0xB41B))
    return link_block(prg, AIR_CONTROL_SPAN, NATIVE_CONTROL_END, CONTROL_FIELDS,
                      CONTROL_LINKS, CONTROL_BRANCH_OFFSETS, directions + (
        (0xB376, 0, bytes((0xA6, 0xEE))),         # Reload the active actor.
        # Test swim direction before updating the active actor's timer.
        (0xB3F8, 10, bytes((0x4A, 0xA9, 0x18, 0x9D, 0x7F, 0x07))),
        (0xB404, 3, bytes((0xC8, 0xC8, 0xBD, 0x3A, 0x01, 0xC9, 0x01))),
        (0xB409, 1, bytes((0xC8,))),             # Keep X as the actor index.
        (0xB40D, 3, bytes((0x79, 0xAC, 0xB2))),  # Index the swim displacement with Y.
        (0xB414, 3, bytes((0x79, 0xB0, 0xB2))),
    ))


def link_ground_direction(prg):
    """Reuse the landing path's direction update and motion calls."""
    air_start, _, _ = AIR_CONTROL_SPAN
    air = link_air_control(prg)
    update_direction = air[0xB286 - air_start:0xB28F - air_start]
    horizontal_motion_call = air[0xB295 - air_start:0xB298 - air_start]
    return update_direction + horizontal_motion_call


def link_camera_entry(prg):
    """Adjust the active actor from the side of the native camera entry."""
    return link_block(prg, CAMERA_ENTRY_SPAN, 0xB033, (
        (0x008B, (0xB01A,)), (0x006F, (0xB021,)), (0x00E0, (0xB023,)),
        (0x003D, (0xB02C,)), (0x039E, (0xB030,)),
    ), (
        (0xAFF9, 0xAE47), (0xAFFE, 0x076A), (0xB003, 0xF456),
        (0xB018, 0xAE79), (0xB026, 0xAE7B),
    ), ((0xB00B, -2),), (
        (0xB000, 2, bytes((0xA6, 0xEE))),           # Select the active actor.
        (0xB005, 2, b''),                          # The probe result remains in A.
        (0xB00D, 6, bytes((0x0A, 0x0A, 0x90, 0xAE73 - (0xAE54 + 2)))),
        (0xB025, 0, bytes((0x29, 0x03))),           # Keep the direction buttons.
    ))


AIR_WORKERS = (
    (CAMERA_ENTRY_SPAN, link_camera_entry),
    (GROUND_DIRECTION_SPAN, link_ground_direction),
    (AIR_CONTROL_SPAN, link_air_control),
    (AIR_MOTION_SPAN, link_air_motion),
)
