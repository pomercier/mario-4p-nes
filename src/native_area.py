"""Relink original area objects and header readers for the banked parser."""

ENTRANCE_WORKERS = (0x94E4, 0x96F4, 0x0C0)
OBJECT_WORKERS = (0x95A4, 0x97BA, 0x214)
ROW_WORKERS = (0x97B8, 0x99D0, 0x161)
HEADER_WORKERS = (0x9919, 0x9B41, 0x16C)
VIDEO_WORKERS = (0x88C2, 0x88AE, 0x257)
TERRAIN_WORKERS = (0x91E8, 0x93FC, 0x12D)
VIDEO_CONTROL_WORKERS = (0x8C73, 0x8E04, 0x55)

VIDEO_QUEUE_REFERENCES = (
    0x88B6, 0x88BE, 0x88C4, 0x88C9, 0x88FE, 0x8904, 0x894B, 0x894E,
    0x898E, 0x8993, 0x899B, 0x89A3, 0x89A8, 0x89B8, 0x89BB,
)
VIDEO_WORDS = (
    (0x88DE, 0x8726), (0x88E3, 0x8727), (0x8918, 0x8945), (0x8928, 0x8945),
    (0x89C0, 0x0768), (0x89F0, 0x89E1), (0x8A09, 0x89E9),
    (0x8A18, 0x06D2), (0x8A1B, 0x89DB), (0x8A2A, 0x06D2), (0x8A2D, 0x06D2),
    (0x8A36, 0x06D2), (0x8A59, 0x8AA8), (0x8A5E, 0x0768), (0x8A8D, 0x8AA8),
    (0x8A95, 0x8495), (0x8ACE, 0x8A4A), (0x8AD4, 0x8A4B),
    (0x8ADA, 0x8A4C), (0x8AE0, 0x8A4D),
)

TERRAIN_WORDS = (
    (0x9402, 0x92F9), (0x9424, 0x90E2), (0x942B, 0x90E6), (0x9446, 0x9176),
    (0x945B, 0x9199), (0x9460, 0x919D), (0x947C, 0x927A), (0x947F, 0x91C4),
    (0x9492, 0x91C8), (0x94AB, 0x91E8), (0x94D4, 0x92F9), (0x94DA, 0x99B7),
    (0x94EF, 0x92F5),
)

ENTRANCE_WORDS = (
    (0x9703, 0x06D3), (0x9706, 0x8653), (0x970B, 0x9504), (0x972E, 0x950E),
    (0x9744, 0x8C73), (0x9746, 0x953A), (0x9748, 0x9563), (0x974A, 0x984B),
    (0x974D, 0x9991), (0x9779, 0x9982), (0x97AE, 0x9953), (0x97B5, 0x9953),
)

OBJECT_WORDS = (
    (0x97BB, 0x9982), (0x97C9, 0x95A1), (0x9807, 0x9991), (0x980E, 0x9985),
    (0x981C, 0x95B9), (0x984C, 0x99A1), (0x9850, 0x972F), (0x9870, 0x9991),
    (0x9885, 0x9985), (0x988A, 0x969A), (0x9899, 0x96C3), (0x98AE, 0x9985),
    (0x98B1, 0x9991), (0x98C0, 0x9686), (0x98CB, 0x9953), (0x98D1, 0x968A),
    (0x98D7, 0x968E), (0x98E6, 0x971E), (0x98F3, 0x0761), (0x9900, 0x972F),
    (0x9905, 0x99A1), (0x991A, 0x99A9), (0x9923, 0xC804), (0x992A, 0x96C3),
    (0x9931, 0x96C5), (0x9937, 0x9953), (0x993C, 0x9985), (0x993F, 0x9991),
    (0x9958, 0x9982), (0x9966, 0x9953), (0x996F, 0x9982), (0x9983, 0x9982),
    (0x9992, 0x9953), (0x9995, 0x9991), (0x999C, 0x9953), (0x99AA, 0x9953),
    (0x99B2, 0x99A1), (0x99C7, 0x010A),
)

# Spawned objects now use the parallel enemy coordinate/state arrays.
OBJECT_FIELDS = (
    (0x8D, (0x9854, 0x990B)), (0x71, (0x9859, 0x9912)),
    (0xA9, (0x985D, 0x9916)), (0xC5, (0x9863, 0x991D)),
    (0x92, (0x99B8,)), (0x76, (0x99BF,)), (0xCA, (0x99C3,)),
)

ROW_WORDS = (
    (0x99E0, 0x9953), (0x99E5, 0x9991), (0x99EC, 0x9953), (0x99F6, 0x97D5),
    (0x99F9, 0x9828), (0x9A04, 0x9985), (0x9A07, 0x97F4), (0x9A0C, 0x0768),
    (0x9A11, 0x97DF), (0x9A14, 0x97E2), (0x9A17, 0x9806), (0x9A1A, 0x9991),
    (0x9A23, 0x9953), (0x9A39, 0x980F), (0x9A3C, 0x9828), (0x9A42, 0x980B),
    (0x9A46, 0x9982), (0x9A4E, 0x9953), (0x9A54, 0x980F), (0x9A57, 0x9841),
    (0x9A5D, 0x980B), (0x9A61, 0x9991), (0x9A67, 0x9953), (0x9A6A, 0x9991),
    (0x9A83, 0x9953), (0x9A86, 0x0463), (0x9A89, 0x99A9), (0x9A8C, 0x0470),
    (0x9A92, 0x0464), (0x9A95, 0x99A1), (0x9A98, 0x046A), (0x9AA2, 0x0463),
    (0x9AB8, 0x9982), (0x9AC8, 0x9890), (0x9ACB, 0x9887), (0x9AD1, 0x9953),
    (0x9AD4, 0x9991), (0x9AD7, 0x972F), (0x9ADA, 0x99A1), (0x9AE4, 0x99A9),
    (0x9B12, 0x990A), (0x9B2D, 0xBE21), (0x9B31, 0x9991), (0x9B34, 0x982C),
)
ROW_FIELDS = ((0x8D, 0x9ADD), (0x71, 0x9AE2), (0xC5, 0x9AE7),
              (0x3F, 0x9AE9), (0xA9, 0x9AF1))

HEADER_WORDS = (
    (0x9B42, 0x9982), (0x9B4C, 0x0463), (0x9B4F, 0x99A1),
    (0x9B55, 0x046A), (0x9B5D, 0x0464), (0x9B67, 0x0470), (0x9B71, 0x0463),
    (0x9B77, 0x9915), (0x9BAD, 0x9991), (0x9BE8, 0x99B5), (0x9BF1, 0x99B3),
    (0x9C04, 0x99E6), (0x9C17, 0x9A85), (0x9C1B, 0x0761), (0x9C1F, 0x9A8D),
    (0x9C26, 0x99DD), (0x9C32, 0x9AB1), (0x9C3A, 0x9AB5), (0x9C3F, 0x9AB6),
    (0x9C47, 0x9AF9), (0x9C4F, 0x9AFD), (0x9C54, 0x9AFE), (0x9C73, 0x06F8),
)


def relocate_words(code, origin, references):
    for reference, target in references:
        offset = reference - origin
        code[offset:offset + 2] = target.to_bytes(2, 'little')


def splice(code, origin, edits):
    """Apply edits from high to low so every position stays a native address."""
    for address, length, replacement in sorted(edits, reverse=True):
        offset = address - origin
        code[offset:offset + length] = replacement


def area_video_workers(prg):
    _, origin, size = VIDEO_WORKERS
    code = bytearray(prg[origin - 0x8000:0x0B08])
    relocate_words(code, origin, VIDEO_WORDS)
    for reference in VIDEO_QUEUE_REFERENCES:
        offset = reference - origin
        address = int.from_bytes(code[offset:offset + 2], 'little')
        code[offset:offset + 2] = (address + 0x0354 - 0x0340).to_bytes(2, 'little')
    # These exits cross the interleaved metatile index and the shorter type load.
    for address in (0x8941, 0x89EC):
        code[address - origin + 1] -= 1
    block_packet_queue = bytes((
        0xA9, 0x00, 0x91, 0x06,    # Clear the old metatile.
        0xA0, 0x55,                # First packet in the secondary VRAM queue.
        0xAD, 0x55, 0x03,          # If occupied, use the second packet.
        0xF0, 0x02, 0xA0, 0x5F,
    ))
    splice(code, origin, (
        (0x88DC, 0, bytes((0x0A,))),              # Index an interleaved metatile pointer.
        (0x8967, 3, bytes((0xA9, 0x06, 0x8D, 0x68, 0x07, 0x60))),  # Publish queue and return.
        (0x89E1, 6, b''),                         # The caller already schedules the frame.
        (0x8A02, 3, bytes((0xA5, 0x0A))),         # LDA area type.
        (0x8A4D, 2, block_packet_queue),
        (0x8A51, 3, bytes((0xA6, 0x0A))),         # LDX area type.
        (0x8A61, 10, b''),                        # Remove the unused interrupt entry.
    ))
    if len(code) != size:
        raise ValueError("Area video workers do not fit bank 4")
    return code


def area_terrain_workers(prg):
    _, origin, size = TERRAIN_WORKERS
    code = bytearray(prg[origin - 0x8000:0x1525])
    relocate_words(code, origin, TERRAIN_WORDS)
    # Only these branches cross a shortened addressing mode.
    for address, adjustment in (
        (0x9470, -1), (0x94B9, -1), (0x94CD, 1), (0x94D1, 1), (0x9518, -1), (0x951D, -1),
    ):
        operand = address - origin + 1
        code[operand] += adjustment
    code[0x950B - origin] = 0x0B             # Area object slot.
    splice(code, origin, (
        (0x946D, 3, bytes((0xA4, 0x0A))),    # LDY area type.
        (0x9472, 3, bytes((0xA5, 0xE4))),    # LDA world number.
        (0x94BB, 3, bytes((0xA5, 0x0A))),    # LDA area type.
        (0x9522, 3, bytes((0x10, 0x9320 - (0x9313 + 2)))),  # Branch on the existing sign.
    ))
    # The object renderer shares the original bit masks referenced at $C68A.
    result = prg[0x468A:0x4692] + code
    if len(result) != size:
        raise ValueError("Area terrain workers do not fit bank 4")
    return result


def area_video_control_workers(prg):
    _, origin, size = VIDEO_CONTROL_WORKERS
    code = bytearray(prg[origin - 0x8000:origin - 0x8000 + size])
    relocate_words(code, origin, ((0x8E1D, 0x076D), (0x8E24, 0x8D16), (0x8E29, 0x8C9C)))
    return code


def area_entrance_workers(prg):
    _, origin, size = ENTRANCE_WORKERS
    code = bytearray(prg[origin - 0x8000:0x17BA])
    relocate_words(code, origin, ENTRANCE_WORDS)
    # Entry tile choices are nonzero here. The banked workers use two-byte
    # conditional transfers in place of the native three-byte jumps.
    redirects = (
        (0x9764, 0x9552, 0x959A), (0x9770, 0x955D, 0x9594),
        (0x9775, 0x9561, 0x959A), (0x9788, 0x9573, 0x959A),
    )
    branches = tuple((native, 3, bytes((0xD0, target - (address + 2))))
                     for native, address, target in redirects)
    for native, address, target in (
        (0x96F7, 0x94E6, 0x94EF), (0x9752, 0x9540, 0x955F),
        (0x9754, 0x9542, 0x9554), (0x9760, 0x954E, 0x9554),
        (0x977D, 0x9568, 0x9575), (0x97A0, 0x958A, 0x95B8),
    ):
        code[native - origin + 1] = target - (address + 2)
    splice(code, origin, branches + (
        (0x96F4, 3, bytes((0xA5, 0xE4))),     # LDA world number.
        (0x96FA, 3, bytes((0xA4, 0x0A))),     # LDY area type.
    ))
    if len(code) != size:
        raise ValueError("Area entrance workers do not fit bank 4")
    return code


def area_object_workers(prg):
    _, origin, size = OBJECT_WORKERS
    code = bytearray(prg[origin - 0x8000:0x19D0])
    relocate_words(code, origin, OBJECT_WORDS)
    for target, references in OBJECT_FIELDS:
        for reference in references:
            code[reference - origin] = target
    splice(code, origin, (
        (0x9872, 3, b''),                      # The length reader already returns Y.
        (0x98C2, 2, bytes((0x38,))),            # Set carry for the row loop.
        (0x98F5, 3, bytes((0x05, 0xE4))),       # ORA world number in zero page.
        (0x99C9, 0, bytes((0x8D, 0x0B, 0x01))),  # Initialize the second actor's field.
    ))
    if len(code) != size:
        raise ValueError("Area object workers do not fit bank 4")
    return code


def area_row_workers(prg):
    _, origin, size = ROW_WORKERS
    code = bytearray(prg[origin - 0x8000:0x1B41])
    relocate_words(code, origin, ROW_WORDS)
    for target, reference in ROW_FIELDS:
        code[reference - origin] = target
    # The empty-row exit now lands at the retained RTS after the removed
    # index helper and the two shortened calls.
    code[0x9B04 - origin + 1] = 0x9914 - (0x98E6 + 2)
    area_type_loads = tuple((address, 3, bytes((0xA4, 0x0A)))
                            for address in (0x99F2, 0x9A2E, 0x9A3E, 0x9A50, 0x9A59, 0x9B20))
    splice(code, origin, area_type_loads + (
        (0x99D4, 3, bytes((0xD0, 0x97D0 - (0x97BC + 2)))),
        (0x9B0B, 3, bytes((0xF0, 0x98F9 - (0x98ED + 2)))),
        (0x9B0E, 3, bytes((0xA4, 0x00))),     # Read the row index directly.
        (0x9B19, 3, bytes((0xA4, 0x00))),
        (0x9B36, 6, b''),                     # Remove the superseded index helper.
    ))
    if len(code) != size:
        raise ValueError("Area row workers do not fit bank 4")
    return code


def area_header_workers(prg):
    _, origin, size = HEADER_WORKERS
    code = bytearray(prg[origin - 0x8000:0x1CB4])
    relocate_words(code, origin, HEADER_WORDS)
    # The carry exit crosses the shortened zero-page LDA below.
    code[0x9B44 - origin + 1] -= 1
    splice(code, origin, (
        (0x9B46, 3, bytes((0xA5, 0x0A))),     # LDA area type.
        (0x9B73, 3, bytes((0xA6, 0x0A))),     # LDX area type.
        (0x9BF6, 2, b''),                     # Redundant leading fill in the tables.
        (0x9C0F, 3, bytes((0x85, 0x0A))),     # STA area type.
        (0x9C13, 3, bytes((0xA4, 0xE4))),     # LDY world number.
        (0x9C38, 0, bytes((0x0A,))),          # ASL A for the interleaved enemy pointers.
        (0x9C43, 3, bytes((0xA4, 0x0A))),     # LDY area type.
        (0x9C4D, 0, bytes((0x0A,))),          # ASL A for the interleaved layout pointers.
        (0x9CAD, 6, bytes((0x90, 0x02, 0xE6, 0xE8))),  # Increment pointer high only on carry.
    ))
    if len(code) != size:
        raise ValueError("Area header workers do not fit bank 4")
    return code


AREA_WORKERS = (
    (VIDEO_WORKERS, area_video_workers),
    (VIDEO_CONTROL_WORKERS, area_video_control_workers),
    (TERRAIN_WORKERS, area_terrain_workers),
    (ENTRANCE_WORKERS, area_entrance_workers),
    (OBJECT_WORKERS, area_object_workers),
    (ROW_WORKERS, area_row_workers),
    (HEADER_WORKERS, area_header_workers),
)
