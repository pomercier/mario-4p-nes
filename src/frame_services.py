"""Generate exact unrolled Four Score reads and native NMI timer updates."""


def timer_decrements(addresses, group_sizes):
    addresses = list(addresses)
    assert sum(group_sizes) == len(addresses)
    offset = 0
    lines = []
    for size in group_sizes:
        group = addresses[offset:offset + size]
        offset += size
        if size > 1:
            # An empty group has the same last A value and flags as its
            # last individual load. The live path keeps native write order.
            lines.append(f'LDA ${group[0]:04X}')
            lines.extend(f'ORA ${address:04X}' for address in group[1:])
            lines.append(f'BEQ FrameTimerDone{group[-1]:04X}')
        for address in group:
            lines.extend((f'LDA ${address:04X}', f'BEQ FrameTimerDone{address:04X}',
                          f'DEC ${address:04X}', f'FrameTimerDone{address:04X}:'))
    return lines


def four_score_reader(tail):
    """Emit the serial read independently of the game-specific input handler."""
    lines = [
        'FastReadFourScore:',
        'LDX #$01',
        'STX $4016',
        'DEX',
        'STX $4016',
    ]
    for first, second in ((0, 1), (2, 3), (4, 5)):
        for _ in range(8):
            lines += ['LDA $4016', 'ROR A', f'ROL ${first:02X}',
                      'LDA $4017', 'ROR A', f'ROL ${second:02X}']
    return lines + [
        # Eight shifts replace every original byte, so sentinel seeds are
        # unnecessary. Native signature comparison overwrites the final C.
        'LDX #$01',
        f'JMP {tail}',
    ]


def controller_publication(origin, gameplay_tail):
    """Publish physical pad snapshots and rising edges in physical port order."""
    # Raw serial byte, frame snapshot, previous held mask, primary edge and
    # optional legacy edge mirror used by the first two players.
    ports = (
        (0x00, 0x01BA, 0xE0, 0x06F6, 0x01BE),
        (0x01, 0x01BB, 0xE1, 0x06F7, 0x01BF),
        (0x02, 0x01BC, 0x01C2, 0x01C0, None),
        (0x03, 0x01BD, 0x01C3, 0x01C1, None),
    )
    lines = [
        f".org ${origin:04X}",
        "PublishControllerState:",
        "    LDA $04",
        "    CMP #$10",
        "    BNE NoFourScore",
        "    LDA $05",
        "    CMP #$20",
        "    BEQ PublishControllerSnapshots",
        "NoFourScore:",
        "    LDA #$00",
        "    STA $02",
        "    STA $03",
        "PublishControllerSnapshots:",
    ]
    for raw, snapshot, held, edge, mirror in ports:
        lines += [
            f"    LDA ${raw:02X}",
            f"    STA ${snapshot:04X}",
            f"    EOR ${held:02X}",
            f"    AND ${raw:02X}",
            f"    STA ${edge:04X}",
        ]
        if mirror is not None:
            lines.append(f"    STA ${mirror:04X}")
        lines += [f"    LDA ${raw:02X}", f"    STA ${held:02X}"]
    return "\n".join(lines + [
        "    LDA $E2",
        "    CMP #$01",
        "    BNE ControllerStateDone",
        f"    JMP {gameplay_tail}",
        "ControllerStateDone:",
        "    RTS",
        "",
    ])


def assembly(extra_players=True, grouped_timers=False):
    lines = [
        '; PRG bank 0 remains mapped throughout these NMI services.',
        '.org $9100',
        *four_score_reader('$8E3E'),
        'FastFrameTimers:',
        'LDA $076B',
        'LSR A',
        'BCC FrameTimersRunning',
        'RTS',
        'FrameTimersRunning:',
        'LDA $DF',
        'BEQ FrameTimersCounters',
        'DEC $DF',
        'BEQ FrameTimersCounters',
        'JMP FrameTimersTick',
        'FrameTimersCounters:',
        'DEC $0770',
        'BMI FrameTimersResetSlow',
        'JMP FrameTimersBase',
        'FrameTimersResetSlow:',
        'LDA #$14',
        'STA $0770',
    ]
    # Preserve the native descending order: sixteen slow timers precede the
    # thirty-one timers updated each frame. All branches stay local.
    if grouped_timers:
        lines += timer_decrements(range(0x079F, 0x078F, -1), (3, 1, 10, 2))
    else:
        lines += timer_decrements(range(0x079F, 0x078F, -1), (1,) * 16)
    if extra_players:
        lines += timer_decrements((0x1B9, 0x1B8, 0x1B7, 0x1B6),
                                  (4,) if grouped_timers else (1,) * 4)
    lines += ['FrameTimersBase:']
    lines += timer_decrements(range(0x078F, 0x0770, -1),
                              (5, 10, 1, 1, 1, 6, 1, 1, 1, 1, 3) if grouped_timers else (1,) * 31)
    if extra_players:
        # X is dead until LDX #$FF below. Keep the native final A there
        # instead of touching the stack around the extra-player timers.
        lines += ['TAX']
        lines += timer_decrements((0x623B, 0x623A, 0x1B5, 0x1B4, 0x6207,
                                   0x6206, 0x6239, 0x6238, 0x1B3, 0x1B2),
                                  (1, 1, 2, 1, 1, 1, 1, 1, 1) if grouped_timers else (1,) * 10)
        lines += ['TXA']
    lines += [
        'LDX #$FF',
        'FrameTimersTick:',
        'INC $09',
        'RTS',
    ]
    lines += ['FastFrameServices:', 'JSR FastFrameTimers',
              'LDA $07A7', 'AND #$02', 'STA $00',
              'LDA $07A8', 'AND #$02', 'EOR $00',
              # The XOR is either 0 or 2: CMP sets exactly the required
              # carry without the branch/CLC/SEC sequence, preserving A/V.
              'CMP #$01', 'FrameRandomSeedReady:']
    for address in range(0x07A7, 0x07AE):
        lines += [f'ROR ${address:04X}']
    lines += ['LDX #$07', 'LDY #$00', 'RTS',
              'FastNMIPrefix:', 'JSR FastFrameServices',
              'LDA $0722', 'BNE FramePrefixScrollReady', 'JSR $FF35',
              'FramePrefixScrollReady:', 'LDA $076B', 'LSR A', 'RTS',
              'FrameServices_End:']
    return '\n'.join(lines) + '\n'


if __name__ == '__main__':
    print(assembly(), end='')
