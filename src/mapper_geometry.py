"""Emit mapper adapters for the shared object geometry workers."""

ACTOR_INDEX = 0xEE
OBJECT_INDEX = 0x0B
RELATIVE_ENTRY = 0xF388
RELATIVE_WORKER = 0xF3BB
OFFSCREEN_ENTRY = 0xF3CC
OFFSCREEN_WORKER = 0xF3F2
SLOT_ENTRY = 0xF5B0
SLOT_PADDING_START = 0xF5AB
SLOT_WORKER_SIZE = 6
# Shift a logical object index to the corresponding position array slot.
SLOT_SHIFTS = (25, 16, 14, 12, 8, 6, 5, 2)
OFFSCREEN_OUTPUTS = ((8, 3), (25, 4), (16, 7), (2, 2), (12, 5))
OFFSCREEN_ADAPTER_SIZE = 7
HORIZONTAL_RANGE_ENTRY = 0xF4F4
VERTICAL_RANGE_ENTRY = 0xF51B
RANGE_LOW_DELTA = 0xED
RANGE_LIMIT = 0xEC
ENEMY_TARGET_ENTRY = 0xF533
BLOCK_CONTACT_ENTRY = 0xF547
BLOCK_CONTACT_END = 0xF56F


def call(address):
    return b'\x20' + address.to_bytes(2, 'little')


def slot_call(shift):
    index = SLOT_SHIFTS.index(shift)
    return call(SLOT_ENTRY + index * SLOT_WORKER_SIZE)


def branch(opcode, address, target):
    displacement = target - (address + 2)
    return bytes((opcode,)) + displacement.to_bytes(1, 'little', signed=True)


def position_delta(low, page, *, y_first):
    """Subtract two paged positions, saving the low delta and returning the page delta."""
    load, subtract = (0xB9, 0xF5) if y_first else (0xB5, 0xF9)
    load_width, subtract_width = (2, 1) if y_first else (1, 2)
    return (
        bytes((load,)) + low.to_bytes(load_width, 'little')
        + bytes((0x38, subtract)) + low.to_bytes(subtract_width, 'little')
        + bytes((0x85, RANGE_LOW_DELTA, load)) + page.to_bytes(load_width, 'little')
        + bytes((subtract,)) + page.to_bytes(subtract_width, 'little')
    )


def range_adapters():
    """Compare actor X and object Y coordinates with the native carry convention."""
    horizontal_limit = 8
    horizontal = bytearray((0xA9, horizontal_limit, 0x85, RANGE_LIMIT))
    horizontal += position_delta(0x8B, 0x6F, y_first=False)
    vertical = bytearray((0x85, RANGE_LIMIT))  # The caller supplies vertical tolerance in A.
    vertical += position_delta(0xC3, 0xA7, y_first=True)

    positive_compare = bytes((0xA5, RANGE_LIMIT, 0xC5, RANGE_LOW_DELTA))
    negative_start = HORIZONTAL_RANGE_ENTRY + len(horizontal) + 2 + len(positive_compare) + 3
    in_range = VERTICAL_RANGE_ENTRY - 5
    done = VERTICAL_RANGE_ENTRY - 1
    for entry, code in ((HORIZONTAL_RANGE_ENTRY, horizontal), (VERTICAL_RANGE_ENTRY, vertical)):
        code += branch(0xD0, entry + len(code), negative_start)
        code += positive_compare + b'\x4c' + in_range.to_bytes(2, 'little')

    # A negative difference can only be within range on the preceding page.
    # CMP sets carry for the following addition when that page is selected.
    horizontal += b'\xc9\xff'
    horizontal += branch(0xD0, HORIZONTAL_RANGE_ENTRY + len(horizontal), done)
    horizontal += bytes((0xA5, RANGE_LOW_DELTA, 0x65, RANGE_LIMIT))
    horizontal += branch(0x90, HORIZONTAL_RANGE_ENTRY + len(horizontal), done)
    horizontal += b'\xa9\x00\x60'  # In range returns zero.
    if HORIZONTAL_RANGE_ENTRY + len(horizontal) != VERTICAL_RANGE_ENTRY:
        raise ValueError('Position range adapters overlap')
    return bytes(horizontal + vertical)


def enemy_target_adapter():
    """Use the random pair slot unless that actor has no remaining lives."""
    random_byte = 0x07A7
    player_lives = 0x075A
    enemy_target = 0x0392
    return (
        b'\xad' + random_byte.to_bytes(2, 'little') + b'\x29\x01\xa8'
        + b'\xb9' + player_lives.to_bytes(2, 'little')
        + b'\x10\x04\x98\x49\x01\xa8'  # Select the other actor if needed.
        + b'\x98\x9d' + enemy_target.to_bytes(2, 'little') + b'\x60'
    )


def block_contact_adapter():
    """Match the probe against both actors and publish the contact owner."""
    checks = ((0x015D, 0x02), (0x015F, 0x06), (0x0161, 0x07))
    pending = 0x00
    last_block_owner = 0x06CE
    contact_owner = 0x0157
    code = bytearray((0xA0, 1, 0x84, pending))  # Start with actor 1 and two possible matches.
    scan = BLOCK_CONTACT_ENTRY + len(code)
    advance = BLOCK_CONTACT_END - 4  # DEY, BPL scan, RTS
    for field, probe in checks:
        code += b'\xb9' + field.to_bytes(2, 'little') + bytes((0xC5, probe))
        code += branch(0xD0, BLOCK_CONTACT_ENTRY + len(code), advance)
    # A sole match uses its pair slot. A second match selects the owner
    # recorded when the most recent block contact was created.
    code += bytes((0x98, 0xC6, pending, 0xF0, 3))
    code += b'\xad' + last_block_owner.to_bytes(2, 'little')
    code += b'\x9d' + contact_owner.to_bytes(2, 'little')
    if BLOCK_CONTACT_ENTRY + len(code) != advance:
        raise ValueError('Block contact adapter overlaps its scan exit')
    code += b'\x88' + branch(0x10, advance + 1, scan) + b'\x60'
    return bytes(code)


def geometry_adapters():
    relative = bytearray((0xA6, ACTOR_INDEX, 0xA0, 0))  # LDX, LDY
    relative += branch(0xF0, RELATIVE_ENTRY + len(relative), RELATIVE_WORKER)
    # Select the relative-coordinate output pair for bubbles, fireballs
    # and debris. Ordinary enemy drawing updates offscreen bits first.
    for shift, output in ((25, 3), (8, 2), (16, 6), (2, 1)):
        if shift == 2:
            relative += call(OFFSCREEN_ENTRY + 3 * OFFSCREEN_ADAPTER_SIZE)
        relative += slot_call(shift) + bytes((0xA0, output))
        relative += branch(0xD0, RELATIVE_ENTRY + len(relative), RELATIVE_WORKER)
    # An auxiliary object publishes both coordinate pairs in succession.
    relative += bytes((0xA6, OBJECT_INDEX)) + slot_call(12) + bytes((0xA0, 4))
    relative += call(RELATIVE_WORKER) + slot_call(14) + b'\xc8'  # INY

    offscreen = bytearray()
    for shift, output in OFFSCREEN_OUTPUTS:
        offscreen += slot_call(shift) + bytes((0xA9, output))  # LDA
        offscreen += branch(0xD0, OFFSCREEN_ENTRY + len(offscreen), OFFSCREEN_WORKER)

    slots = bytearray(SLOT_ENTRY - SLOT_PADDING_START)
    for shift in SLOT_SHIFTS:
        # TXA, SEC, SBC #(-shift), TAX, RTS preserves the carry and
        # overflow convention of the geometry callers as well as X.
        slots.extend((0x8A, 0x38, 0xE9, (-shift) & 0xFF, 0xAA, 0x60))

    if RELATIVE_ENTRY + len(relative) != RELATIVE_WORKER:
        raise ValueError('Relative adapters overlap their worker')
    if OFFSCREEN_ENTRY + len(offscreen) != OFFSCREEN_WORKER - 3:
        raise ValueError('Offscreen adapters overlap the player entry')
    return (
        (RELATIVE_ENTRY, bytes(relative)),
        (OFFSCREEN_ENTRY, bytes(offscreen)),
        (HORIZONTAL_RANGE_ENTRY, range_adapters()),
        (ENEMY_TARGET_ENTRY, enemy_target_adapter()),
        (BLOCK_CONTACT_ENTRY, block_contact_adapter()),
        (SLOT_PADDING_START, bytes(slots)),
    )
