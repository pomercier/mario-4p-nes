"""Relink original group spawning and enemy initialization for bank 6."""

SPAWN_SPAN = (0xC734, 0x46B7, 0x138)

# RAM operands in the relocated initializer. A single native field may
# occur in several branches or in both its update and reset paths.
RAM_REFERENCES = (
    (0x06DA, (0xC743, 0xC74C, 0xC758, 0xC764, 0xC767)),
    (0x041B, (0xC770, 0xC816)),
    (0x0786, (0xC775,)),
    (0x0764, (0xC7A6,)),
    (0x06D1, (0xC7CB, 0xC7FD)),
    (0x043B, (0xC810,)),
    (0x048C, (0xC859,)),
)
INDEXED_ENEMY_FIELDS = (
    (0x71, (0xC7DF,)), (0x8D, (0xC7E3,)), (0xA9, (0xC7F6,)),
    (0x3F, (0xC807, 0xC855)), (0x26, (0xC80A, 0xC841)), (0x58, (0xC80C,)),
    (0xC5, (0xC7F2, 0xC80E, 0xC85D, 0xC85F)), (0x1E, (0xC851,)),
)

# Link the initializers and data lookups at their native worker boundaries.
ROM_REFERENCES = (
    (0xC719, (0xC73E,)), (0xC709, (0xC755,)), (0xC753, (0xC761,)),
    (0xC711, (0xC76A,)), (0xC657, (0xC76D,)), (0xC2B9, (0xC778, 0xC7FA)),
    (0xC2AB, (0xC802,)), (0xC858, (0xC81B,)), (0x8C73, (0xC826,)),
    (0xC8E8, (0xC868,)),
)
ENEMY_DISPATCH_LINKS = {
    0xC3A4: 0xC3F5, 0xC7B7: 0xC834, 0xC4A8: 0xC500,
    0xC5A3: 0xC622, 0xC63D: 0xC6BC, 0xC69C: 0xC71B,
}


def relocate_enemy_spawn(prg):
    destination, source, size = SPAWN_SPAN
    code = bytearray(prg[source:source + size])
    for target, references in RAM_REFERENCES + ROM_REFERENCES:
        address = target.to_bytes(2, 'little')
        for reference in references:
            offset = reference - destination
            code[offset:offset + 2] = address
    for field, references in INDEXED_ENEMY_FIELDS:
        for reference in references:
            code[reference - destination] = field
    for reference in range(0xC828, 0xC834, 2):
        offset = reference - destination
        source_target = int.from_bytes(code[offset:offset + 2], 'little')
        code[offset:offset + 2] = ENEMY_DISPATCH_LINKS[source_target].to_bytes(2, 'little')
    return code
