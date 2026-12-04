"""Batch native enemy rows, preserving visible OAM and reclaiming transparent padding."""


def batched_stores():
    lines = ['.org $D700', 'FastEnemyRows:',
             'CPY #$E9', 'BCC EnemyRowsYFits', 'JMP EnemyRowsNative', 'EnemyRowsYFits:',
             'CPX #$FB', 'BCC EnemyRowsXFits', 'JMP EnemyRowsNative', 'EnemyRowsXFits:',
             'LDA $05']
    for offset in (0, 8, 16):
        lines += [f'STA ${0x203+offset:04X},Y']
    lines += ['CLC', 'ADC #$08']
    for offset in (0, 8, 16):
        lines += [f'STA ${0x207+offset:04X},Y']
    lines += ['LDA $02']
    for offset in (0, 8, 16):
        lines += [f'STA ${0x200+offset:04X},Y', f'STA ${0x204+offset:04X},Y',
                  'CLC', 'ADC #$08']
    lines += ['STA $02', 'LDA $03', 'AND #$02', 'BEQ EnemyRowsRight',
              'LDA $04', 'ORA #$40', 'BNE EnemyRowsLeft',
              'EnemyRowsRight:', 'LDA $04']
    for flipped in (False, True):
        if flipped:
            lines += ['EnemyRowsLeft:']
        for offset in (0, 8, 16):
            lines += [f'STA ${0x202+offset:04X},Y', f'STA ${0x206+offset:04X},Y']
        for row in range(3):
            offset = row * 8
            lines += [f'LDA ${0xE949+2*row:04X},X']
            if row == 2:
                lines += ['STA $00']
            lines += [f'STA ${0x201+offset+4*flipped:04X},Y', f'LDA ${0xE94A+2*row:04X},X']
            if row == 2:
                lines += ['STA $01']
            lines += [f'STA ${0x205+offset-4*flipped:04X},Y']
        if not flipped:
            lines += ['JMP EnemyRowsDone']
    lines += ['EnemyRowsDone:',
              'LDA $0109', 'BNE EnemyPaddingReady',
              'LDA $E949,X', 'CMP #$FC', 'BNE EnemyPaddingReady',
              'LDA $E94A,X', 'CMP #$FC', 'BNE EnemyPaddingReady',
              'LDA #$F8', 'STA $0200,Y', 'STA $0204,Y', 'EnemyPaddingReady:',
              # The third Y+8 determines C/V. The final two INX set N/Z.
              'TXA', 'CLC', 'ADC #$04', 'TAX',
              'TYA', 'CLC', 'ADC #$10', 'CLC', 'ADC #$08', 'TAY', 'INX', 'INX', 'RTS',
              'EnemyRowsNative:', 'JSR $F4A2', 'JSR $F4A2', 'JMP $F4A2']
    return '\n'.join(lines)+'\n'


def assembly(batch_writes=False):
    if batch_writes:
        return batched_stores()

    lines=['.org $D700','FastEnemyRows:',
           'CPY #$E9','BCC EnemyRowsYFits','JMP EnemyRowsNative','EnemyRowsYFits:',
           'CPX #$FB','BCC EnemyRowsXFits','JMP EnemyRowsNative','EnemyRowsXFits:',
           'LDA $05','CLC','ADC #$08','STA $01',
           'LDA $03','AND #$02','BEQ EnemyRowsRight',
           'LDA #$40','ORA $04','STA $00','JMP EnemyRowsL',
           'EnemyRowsRight:','LDA $04','STA $00','JMP EnemyRowsR']
    for flip in (False,True):
        lines += ['EnemyRowsL:' if flip else 'EnemyRowsR:']
        lines += ['LDA $00']
        for row in range(3):
            lines += [f'STA ${0x202+row*8:04X},Y',f'STA ${0x206+row*8:04X},Y']
        lines += ['LDA $05']
        for row in range(3):lines += [f'STA ${0x203+row*8:04X},Y']
        lines += ['LDA $01']
        for row in range(3):lines += [f'STA ${0x207+row*8:04X},Y']
        for row in range(3):
            off=row*8
            lines += [f'LDA ${0xE949+2*row+int(flip):04X},X',f'STA ${0x201+off:04X},Y',
                      f'LDA ${0xE949+2*row+int(not flip):04X},X',f'STA ${0x205+off:04X},Y',
                      'LDA $02',f'STA ${0x200+off:04X},Y',f'STA ${0x204+off:04X},Y',
                      'CLC','ADC #$08','STA $02']
        lines += ['JMP EnemyRowsDone']
    lines += ['EnemyRowsDone:',
              # Only a non-reversed, wholly transparent padding row may be
              # excluded from the hardware's eight-sprites-per-line count.
              # All logical geometry and allocated records remain present.
              'LDA $0109','BNE EnemyPaddingReady',
              'LDA $E949,X','CMP #$FC','BNE EnemyPaddingReady',
              'LDA $E94A,X','CMP #$FC','BNE EnemyPaddingReady',
              'LDA #$F8','STA $0200,Y','STA $0204,Y','EnemyPaddingReady:',
              # Restore the exact native tile scratch from the third row.
              'LDA $E94D,X','STA $00','LDA $E94E,X','STA $01',
              # The final Y+8 produces native C/V. Two INXs then set native
              # N/Z, while A remains the new Y, including X wrap at FA+6.
              'TXA','CLC','ADC #$04','TAX',
              'TYA','CLC','ADC #$10','CLC','ADC #$08','TAY','INX','INX','RTS',
              'EnemyRowsNative:','JSR $F4A2','JSR $F4A2','JMP $F4A2']
    return '\n'.join(lines)+'\n'
