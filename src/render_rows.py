"""Unroll native player rows without changing pose selection or sprite data."""


SPLIT_DISPATCH = 0xCF3D
SPLIT_NATIVE = 0xD64B
SPLIT_CUSTOM = 0xD979
SLOW_CONTINUE = 0xD4ED
SPLIT_TRANSPARENCY = 0xDF80


def assembly(batch_split_rows=False, stream_custom_tiles=False):
    lines = ['.org $C500', 'RenderRows:',
             'LDA $07', 'BNE RowsNotEmpty', 'RTS', 'RowsNotEmpty:',
             'CMP #$05', 'BCC CountOK', 'JMP RenderRowSlow', 'CountOK:',
             # Native row-by-row X/Y increments wrap at eight bits. Absolute
             # offsets in the unrolled body must not cross those boundaries.
             'CPY #$E1', 'BCC RowYFits', 'JMP RenderRowSlow', 'RowYFits:',
             'CPX #$F9', 'BCC RowXFits', 'JMP RenderRowSlow', 'RowXFits:',
             'LDA $05', 'CLC', 'ADC #$08', 'STA $01',
             'LDA $03', 'AND #$02', 'BEQ AttrRight',
             'LDA #$40', 'AttrRight:', 'ORA $04', 'STA $04',
             # All aligned small poses 60..B8 begin with two FC rows. Keep
             # their four records transparent/offscreen, advance the exact
             # native geometry, and avoid writing irrelevant X/attributes.
             'CPX #$60', 'BCC BlankBatchDone', 'CPX #$C0', 'BCS BlankBatchDone',
             'TXA', 'AND #$07', 'BNE BlankBatchDone',
             'LDA $07', 'CMP #$02', 'BCC BlankBatchDone',
             'LDA #$F8', 'STA $0200,Y', 'STA $0204,Y', 'STA $0208,Y', 'STA $020C,Y',
             'LDA #$FC', 'STA $0201,Y', 'STA $0205,Y', 'STA $0209,Y', 'STA $020D,Y',
             'LDA $02', 'CLC', 'ADC #$10', 'STA $02',
             'TXA', 'CLC', 'ADC #$04', 'TAX',
             'TYA', 'CLC', 'ADC #$10', 'TAY',
             'DEC $07', 'DEC $07', 'BEQ Empty', 'BlankBatchDone:',
             'LDA $01C8', 'CMP #$44', 'BCS Custom',
             # In the native immutable tile table, every even pair through
             # C7 is either entirely transparent or entirely visible. Odd and
             # code-overshoot poses retain the fully general slow path below.
             # Aligned poses have no FC in rows 1..3 after the small-pose
             # batch. Its X+4 remainder is also safe while at most two rows
             # remain. Every other raw pose keeps the general native loop.
             'TXA', 'AND #$07', 'BEQ NativeAligned', 'CMP #$04', 'BNE NativeGeneral',
             'LDA $07', 'CMP #$03', 'BCS NativeGeneral', 'NativeAligned:',
             'CPX #$C2', 'BCS NativeGeneral',
             'LDA $03', 'AND #$02', 'BEQ NativeR0', 'JMP NativeLeft',
             'Custom:', 'TXA', 'AND #$07', 'BEQ CustomAligned',
             'CMP #$04', 'BNE CustomGeneral', 'LDA $07', 'CMP #$03', 'BCS CustomGeneral',
             'CustomAligned:', 'CPX #$C0', 'BCC CustomFast', 'CustomGeneral:',
             'JMP SplitCustomEntry' if batch_split_rows else 'JMP RenderRowSlow',
             'CustomFast:', 'TYA', 'SEC', 'SBC $EB', 'LSR A', 'LSR A',
             'CLC', 'ADC $06', 'STA $00', 'CPX #$60', 'BCC CustomReady',
             'LDA $00', 'SEC', 'SBC #$04', 'STA $00',
             'CustomReady:', 'LDA $03', 'AND #$02', 'BEQ CustomRight',
             'JMP CustomL0', 'CustomRight:', 'JMP CustomR0',
             'NativeGeneral:', 'JMP SplitNativeEntry' if batch_split_rows else 'JMP RenderRowSlow',
             'Empty:', 'RTS']
    if batch_split_rows:
        lines[:0] = [f'SplitNativeEntry = ${SPLIT_DISPATCH:04X}',
                     f'SplitCustomEntry = ${SPLIT_DISPATCH + 0x10:04X}',
                     f'SlowContinue = ${SLOW_CONTINUE:04X}']
    for custom in (False, True):
        for flip in (False, True):
            prefix = ('Custom' if custom else 'Native') + ('L' if flip else 'R')
            if prefix == 'NativeL':
                lines += ['NativeLeft:']
            for row in range(4):
                off = row * 8
                lines += [f'{prefix}{row}:']
                if custom and stream_custom_tiles:
                    if row == 0:
                        lines.extend(stream_custom_first_row(prefix, flip))
                    else:
                        for column in (0, 1):
                            offset = off + 4 * (column ^ flip)
                            lines += ['CLC', 'ADC #$01', f'STA ${0x201 + offset:04X},Y']
                elif custom:
                    if row==0:
                        lines += [f'LDA $EFFB,X', 'CMP #$FC', f'BEQ {prefix}Blank{row}']
                    lines += ['LDA $00', 'CLC', f'ADC #${2*row+int(flip):02X}',
                              f'STA ${0x201+off:04X},Y',
                              'SEC' if flip else 'CLC', 'SBC #$01' if flip else 'ADC #$01',
                              f'STA ${0x205+off:04X},Y']
                    if row==0:lines += ['LDA $02']
                    if row==0:
                        lines += [f'JMP {prefix}Position{row}', f'{prefix}Blank{row}:',
                                  'LDA #$FC', f'STA ${0x201+off:04X},Y', f'STA ${0x205+off:04X},Y',
                                  'LDA #$F8', f'{prefix}Position{row}:']
                else:
                    lines += [f'LDA ${0xEFFB+2*row+int(flip):04X},X', f'STA ${0x201+off:04X},Y',
                              f'LDA ${0xEFFB+2*row+int(not flip):04X},X', f'STA ${0x205+off:04X},Y']
                    if row==0:
                        lines += ['CMP #$FC', f'BNE {prefix}VisibleY', 'LDA #$F8',
                                  f'BNE {prefix}StoreY', f'{prefix}VisibleY:',
                                  'LDA $02', f'{prefix}StoreY:']
                if row==0 and not (custom and stream_custom_tiles):
                    lines += [f'STA ${0x200+off:04X},Y', f'STA ${0x204+off:04X},Y',
                              'LDA $02', 'CLC', 'ADC #$08', 'STA $02']
                lines += ['DEC $07']
                if row < 3:
                    lines += [f'BNE {prefix}{row+1}', f'JMP Done{row+1}']
                else:
                    lines += ['JMP Done4']
    for count in range(1, 5):
        # The epilogue already knows exactly how many rows were drawn. Batch
        # their constant fields here: one load per field, no count dispatch,
        # and no writes to any record outside this invocation.
        lines += [f'Done{count}:']
        if count>1:
            # Row zero retains its transparent-sprite policy in the body.
            # Remaining aligned rows are visible; stream their Y coordinate
            # from A, updating the geometry scratch once at the end.
            lines += ['LDA $02']
            for row in range(1,count):
                lines += [f'STA ${0x200+row*8:04X},Y', f'STA ${0x204+row*8:04X},Y',
                          'CLC', 'ADC #$08']
            lines += ['STA $02']
        lines += ['LDA $04']
        for row in range(count):
            lines += [f'STA ${0x202+row*8:04X},Y', f'STA ${0x206+row*8:04X},Y']
        lines += ['LDA $05']
        for row in range(count):lines += [f'STA ${0x203+row*8:04X},Y']
        lines += ['LDA $01']
        for row in range(count):lines += [f'STA ${0x207+row*8:04X},Y']
        lines += ['TXA', 'CLC', f'ADC #${2*count:02X}', 'TAX',
                  'TYA', 'CLC', f'ADC #${8*count:02X}', 'TAY', 'BIT $07', 'RTS']
    lines += '''RenderRowSlow:
    LDA $01C8
    CMP #$44
    BCS RowSlowCustom
RowSlowNative:
    LDA $EFFB,X
    STA $00
    LDA $EFFC,X
NativeGeneralDraw:
    JSR $F4AA
    JSR HideTransparentNativeSprites
    JMP $F244
RowSlowCustom:
    LDA $EFFB,X
    CMP #$FC
    BEQ RowSlowBlank
    TYA
    SEC
    SBC $EB
    LSR A
    LSR A
    STA $00
    CPX #$60
    BCC RowSlowTile
    CPX #$C0
    BCS RowSlowTile
    LDA $00
    SEC
    SBC #$04
    STA $00
RowSlowTile:
    LDA $00
    CLC
    ADC $06
    STA $00
    ADC #$01
    JSR $F4AA
    JMP $F244
RowSlowBlank:
    LDA #$FC
    STA $00
    JSR $F4AA
    LDA #$F8
    STA $01F8,Y
    STA $01FC,Y
    JMP $F244
HideTransparentNativeSprites:
    TYA
    SEC
    SBC #$08
    TAY
    LDA $0201,Y
    CMP #$FC
    BNE NativeSlowRight
    LDA #$F8
    STA $0200,Y
NativeSlowRight:
    LDA $0205,Y
    CMP #$FC
    BNE NativeSlowDone
    LDA #$F8
    STA $0204,Y
NativeSlowDone:
    TYA
    CLC
    ADC #$08
    TAY
    RTS
'''.strip().splitlines()
    source = '\n'.join(lines) + '\n'
    if stream_custom_tiles:
        source = f'HideTransparentNativeSprites = ${SPLIT_TRANSPARENCY:04X}\n' + source[:source.index('HideTransparentNativeSprites:\n')]
    return source.replace('JMP $F244', 'JMP SlowContinue') if batch_split_rows else source


def stream_custom_first_row(prefix, flip):
    # The first row alone may be transparent. Draw its Y before the
    # tiles so A can carry consecutive tile numbers through the body.
    y_positions = ['STA $0200,Y', 'STA $0204,Y',
                   'LDA $02', 'CLC', 'ADC #$08', 'STA $02']
    first = 0x201 + 4 * int(flip)
    second = 0x205 - 4 * int(flip)
    return ['LDA $EFFB,X', 'CMP #$FC', f'BNE {prefix}Opaque',
            'STA $0201,Y', 'STA $0205,Y', 'LDA #$F8',
            *y_positions, 'LDA $00', 'CLC', 'ADC #$01', f'JMP {prefix}Tail',
            f'{prefix}Opaque:', 'LDA $02', *y_positions,
            'LDA $00', f'STA ${first:04X},Y', 'CLC', 'ADC #$01', f'STA ${second:04X},Y',
            f'{prefix}Tail:']


def split_row_segments(symbols, stream_custom_tiles=False):
    """Draw a known opaque three-row animation tail in the mapped PRG bank."""
    native_slow = symbols["RowSlowNative"]
    custom_slow = symbols["RowSlowCustom"]
    done = symbols["Done3"]
    dispatch = f"""
    CPX #$CA
    BNE NativeFallback
    LDA $07
    CMP #$03
    BEQ SplitStart
NativeFallback:
    JMP ${native_slow:04X}
.org ${SPLIT_DISPATCH + 0x10:04X}
    CPX #$CA
    BNE CustomFallback
    LDA $07
    CMP #$03
    BNE CustomFallback
    TYA
    SEC
    SBC $EB
    CMP #$08
    BNE CustomFallback
    LDA $06
    CMP #$F9
    BCC SplitStart
CustomFallback:
    JMP ${custom_slow:04X}
SplitStart:
    ; Both entries already prepared attributes and the right-side X.
    LDA $02
    STA $0200,Y
    STA $0204,Y
    CLC
    ADC #$08
    STA $02
    LDA #$00
    STA $07
    LDA $01C8
    CMP #$44
    BCC NativeBatch
    JMP ${SPLIT_CUSTOM:04X}
NativeBatch:
    JMP ${SPLIT_NATIVE:04X}
"""
    native = ['LDA $03', 'AND #$02', 'BEQ FirstColumn', 'INX', 'FirstColumn:']
    for column in (0, 4):
        if column:
            native += ['TXA', 'EOR #$01', 'TAX']
        for row in range(3):
            native += [f'LDA ${0xEFFB + 2 * row:04X},X',
                       f'STA ${0x0201 + row * 8 + column:04X},Y']
    native += ['TXA', 'AND #$FE', 'TAX', f'JMP ${done:04X}']
    custom = ['LDA $03', 'AND #$02', 'BEQ RightFacing']
    for flip in (True, False):
        if not flip:
            custom += ['RightFacing:']
        custom += ['LDA $06', 'CLC', 'ADC #$02']
        for index in range(6):
            if index:
                custom.append('ADC #$01')
            offset = (index // 2) * 8 + 4 * ((index % 2) ^ flip)
            custom.append(f'STA ${0x0201 + offset:04X},Y')
        custom.append(f'JMP ${done:04X}')
    segments = {
        SPLIT_DISPATCH: dispatch,
        SPLIT_NATIVE: '\n'.join(native),
        SPLIT_CUSTOM: '\n'.join(custom),
        SLOW_CONTINUE: 'DEC $07\nBEQ Done\nJMP $C500\nDone:\nRTS',
    }
    if stream_custom_tiles:
        source = assembly()
        segments[SPLIT_TRANSPARENCY] = source[source.index('HideTransparentNativeSprites:\n'):]
    return segments
