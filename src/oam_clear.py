"""Generate exact OAM Y-byte clearing chains for native aligned entry points."""


def _table(lines, name, targets, high):
    lines.append(name + ':')
    operator = '>' if high else '<'
    for start in range(0, 256, 8):
        lines.append('.db ' + ','.join(f'{operator}({label}-1)'
                                      for label in targets[start:start + 8]))


def assembly(exact_fit=False, clear_descending_tail=False, full_descending=False):
    lines = [
        '; Bank 1, mapped at $C000. Y must be a multiple of four.',
        '; Call with A=$F8. Both entries preserve X, V, D and I.',
        '.org $CE00',
        'FastClearOAMUp:',
        'LDA ClearOAMUpHigh,Y',
        'PHA',
        'LDA ClearOAMUpLow,Y',
        'PHA',
        'LDA #$F8',
        'RTS',
        'FastClearOAMDown:',
    ]
    lines += [
        'LDA ClearOAMDownHigh,Y',
        'PHA',
        'LDA ClearOAMDownLow,Y',
        'PHA',
        'LDA #$F8',
        'RTS',
    ]
    for offset in range(0, 256, 4):
        lines += [f'ClearOAMUp{offset:02X}:', f'STA ${0x0200 + offset:04X}']
    lines += ['ClearOAMUpDone:', 'LDY #$00', 'RTS']
    for offset in range(0xFC, 0x80, -4):
        lines += [f'ClearOAMDown{offset:02X}:', f'STA ${0x0200 + offset:04X}']
    lines += ['ClearOAMDownDone:']
    if clear_descending_tail:
        # $FC is the exclusive upper boundary for descending allocations.
        # The record can still contain zeroed RAM or an earlier ascending
        # sprite. Hide it before the next DMA in either case.
        if full_descending:
            # High-origin frames can now allocate the last record.
            lines += ['LDY $06DC', 'CPY #$FC', 'BEQ OAMDownReturn']
        lines += ['STA $02FC', 'OAMDownReturn:']
    lines += ['LDY #$80', 'CLC', 'RTS',
              # Each table occupies a page so every indexed lookup is four
              # cycles, independently of the starting sprite offset.
              '.align 256,$FF']
    up_targets = [f'ClearOAMUp{index & 0xFC:02X}' for index in range(256)]
    if exact_fit:
        # The ascending allocator uses this unaligned cursor only when full.
        up_targets[0xFE] = 'ClearOAMUpDone'
    down_targets = []
    for index in range(256):
        aligned = index & 0xFC
        if aligned == 0:
            target = 'ClearOAMDownF8' if clear_descending_tail and not full_descending else 'ClearOAMDownFC'
        elif aligned >= 0x88:
            target = f'ClearOAMDown{aligned - 4:02X}'
        else:
            target = 'ClearOAMDownDone'
        down_targets.append(target)
    for prefix, targets in (('ClearOAMUp', up_targets), ('ClearOAMDown', down_targets)):
        _table(lines, prefix + 'Low', targets, False)
        _table(lines, prefix + 'High', targets, True)
    lines += ['OAMClear_End:']
    return '\n'.join(lines) + '\n'


if __name__ == '__main__':
    print(assembly(), end='')
