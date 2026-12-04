"""Generate exact zero-group fast paths; canonical field list remains unchanged."""
import re
GROUPS=((0x70D,0x70E,0x70F,0x710),(0x752,0x753),
        (0x45B,0x45C,0x77C,0x77D),(0x70B,0x70C,0x711,0x712),(0x798,0x799,0x79A,0x79B),(0x3D0,0x3D1))
EQUAL_FIELDS=(0x0D,0xE5,0xE6,0xA7,0xA8,0x75A,0x75B,0x13A,0x13B,
              0x3C3,0x3C4,0x47E,0x47F,0x707,0x708,0x709,0x70A,
              0x1C,0x1D,0x6F,0x70,0x14F,0x150,0x6C7,0x6C8,
              0x703,0x704,0x705,0x6C9,0x6CA)
PATTERN=r'    LDA \$([0-9A-F]+)\n    LDY \$([0-9A-F]+)\n    STA \$[0-9A-F]+\n    STY \$[0-9A-F]+\n'
PROFILED_EQUAL_FIELDS=(
    0x0C, 0x24, 0x25, 0x3D, 0x3E, 0x56, 0x57,
    0x45D, 0x45E, 0x151, 0x152, 0x75E, 0x75F, 0x772, 0x773,
    0x6F2, 0x6F3, 0x6F9, 0x6FA, 0x7ED, 0x7EE, 0x7F3, 0x7F4,
    0x774, 0x775, 0x706, 0x776, 0x777,
)
RESIDENT_IO_FIELDS = (0x06F6, 0x06F7, 0x07ED, 0x07EE, 0x07F3, 0x07F4)
RESIDENT_COIN_TALLIES = (0x075E, 0x075F)
RESIDENT_SHOT_CURSORS = (0x06F2, 0x06F3)
RESIDENT_SPRING_TIMERS = (0x077C, 0x077D)
RESIDENT_HORIZONTAL_FRACTIONS = (0x0400, 0x0401)
RESIDENT_VERTICAL_POSITION = (0x0419, 0x041A)
RESIDENT_PREVIOUS_ACTIONS = (0x0151, 0x0152)


def assembly(source, profiled=False, spring_contacts=False, pipe_entrance=False,
             resident_player_boxes=False, resident_io=False, resident_coin_tallies=False,
             resident_shot_cursors=False, resident_springs=False, resident_horizontal_fractions=False,
             resident_vertical_position=False, resident_previous_actions=False):
    matches=list(re.finditer(PATTERN,source))
    if resident_player_boxes:
        from resident_player_boxes import BOX_BYTES, NATIVE_BOX_START, update_selectors
        box_fields = set(range(NATIVE_BOX_START, NATIVE_BOX_START + BOX_BYTES))
        matches = [m for m in matches if int(m[1], 16) not in box_fields]
    else:
        box_fields = set()
    resident_fields = set(RESIDENT_IO_FIELDS) if resident_io else set()
    if resident_coin_tallies:
        resident_fields.update(RESIDENT_COIN_TALLIES)
    if resident_shot_cursors:
        resident_fields.update(RESIDENT_SHOT_CURSORS)
    if resident_springs:
        resident_fields.update(RESIDENT_SPRING_TIMERS)
    if resident_horizontal_fractions:
        resident_fields.update(RESIDENT_HORIZONTAL_FRACTIONS)
    if resident_vertical_position:
        resident_fields.update(RESIDENT_VERTICAL_POSITION)
    if resident_previous_actions:
        resident_fields.update(RESIDENT_PREVIOUS_ACTIONS)
    matches = [match for match in matches if int(match[1], 16) not in resident_fields]
    fields={int(m[1],16):m for m in matches}
    equal_fields=set(EQUAL_FIELDS)
    if profiled:
        equal_fields.update(PROFILED_EQUAL_FIELDS)
    # Split plain state exchange across existing bank-1 slack. Both routines
    # stay mapped together; no new bank writes or WRAM are necessary.
    # Keep the first A5 opcode: DrawPlayerRow uses it as bank-1 identity.
    group_for={n:i for i,g in enumerate(GROUPS) for n in g}
    moved=[m for m in matches[1:] if int(m[1],16) not in equal_fields and int(m[1],16) not in group_for]
    if profiled:
        # Keep the conditionally assembled WRAM fields in the main routine.
        moved=[m for m in moved if int(m[2],16)<0x6000]
    moved=moved[:24]
    moved_names={int(m[1],16) for m in moved}
    helper='.org $CCF0\nSwapPlainFields:\n'+''.join(m[0] for m in moved)+'    RTS\n'
    # The expanded measured set uses the existing bank-1 reservation.
    # These fields have distinct addresses, so their order is immaterial.
    deferred=(0x24,0x25,0x3D,0x3E,0x56,0x57,0x45D,0x45E,
              0x151,0x152,0x75E,0x75F,0x772,0x773) if profiled else ()
    deferred=tuple(n for n in deferred if n in fields)
    def compare(m):
        n,extra=int(m[1],16),int(m[2],16)
        addr=f'${n:02X}' if profiled and n<256 else f'${n:04X}'
        preserve='    PHP\n' if profiled and n==0x0C else ''
        return f'    LDA {addr}\n'+preserve+f'    CMP ${extra:04X}\n    BEQ SameInline{n:04X}\n'+m[0].split('\n',1)[1]+f'SameInline{n:04X}:\n'

    constants='.org $C950\nSwapEqualFields:\n'+''.join(compare(fields[n]) for n in deferred)+'    RTS\n'
    def replace(m):
        n=int(m[1],16)
        if n in box_fields or n in resident_fields:
            return ''
        if n in deferred:
            return '    JSR $C950\n' if n==deferred[0] else ''
        if n in equal_fields:
            return compare(m)
        if n in moved_names:return '    JSR $CCF0\n' if n==int(moved[0][1],16) else ''
        if n not in group_for:return m[0]
        i=group_for[n];g=tuple(field for field in GROUPS[i] if field in fields)
        # Canonical source already guards these timers; avoid a second OR scan.
        if g==(0x798,0x799,0x79A,0x79B):return m[0]
        if n!=g[0]:return ''
        addresses=[int(fields[a][j],16) for a in g for j in (1,2)]
        check=''.join(f'    {"LDA" if k==0 else "ORA"} ${a:04X}\n' for k,a in enumerate(addresses))
        payload=''.join(fields[a][0] for a in g)
        if pipe_entrance and g[0]==0x752:
            payload='    JSR $CA40\n'+payload
        if spring_contacts and not resident_springs and g[0]==0x70D:
            # One of the pairs is using the spring animation group. If
            # both phases are zero, the next landing initializes its own
            # impulse before reading it.
            payload+=('    LDA $06D7\n    LDY $6270\n    STA $6270\n    STY $06D7\n'
                      '    LDA $06D8\n    LDY $6271\n    STA $6271\n    STY $06D8\n')
        return check+f'    BEQ EqualZeroGroup{i}\n'+payload+f'EqualZeroGroup{i}:\n'
    main=re.sub(PATTERN,replace,source)
    # Preserve input C/V/I/D before comparisons. The untouched climb-tail
    # then computes native A/Y/N/Z exactly. Keep the leading A5 bank marker.
    first=matches[0][0]
    if not profiled:
        main=main.replace(first,first+'    PHP\n',1)
    main=main.replace('    LDA $077F\n    ORA $0780',
                      (update_selectors() if resident_player_boxes else '')
                      +'    PLP\n    LDA $077F\n    ORA $0780',1)
    return main,helper,constants
