"""Compact physical-order HUD, entirely above the native scenery rows.

Read order is Mario/Luigi on row two, Toad/Peach on row three.
The Toad coin remains at column11 to preserve the native sprite-zero hit.
"""
def assembly():
    lines=['.org $C900','CopyExtraHUD:','TYA','PHA','LDX #$00',
           'CopyCompactHUDByte:','LDA CompactHUDPackets,X','STA $0301,Y','INY','INX',
           'CPX #CompactHUDPacketsEnd-CompactHUDPackets','BNE CopyCompactHUDByte',
           'STY $0300','PLA','TAY','LDX #$00','CopyCompactScores:']
    for source,destination in ((0x7DE,0x305),(0x7E4,0x313),(0x7CC,0x327),(0x7D2,0x335)):
        lines += [f'LDA ${source:04X},X',f'STA ${destination:04X},Y']
    lines += ['INY','INX','CPX #$05','BNE CopyCompactScores','LDA #$00']
    for destination in (0x305,0x313,0x327,0x335):lines += [f'STA ${destination:04X},Y']
    # Y is now the original append offset plus five.
    for source,destination in ((0x7ED,0x30A),(0x7EE,0x30B),(0x7F3,0x316),(0x7F4,0x317),
                               (0x6200,0x32C),(0x6201,0x32D),(0x6202,0x338),(0x6203,0x339),
                               (0x7F8,0x33B),(0x7F9,0x33C),(0x7FA,0x33D)):
        lines += [f'LDA ${source:04X}',f'STA ${destination:04X},Y']
    lines += ['LDA $E4','CLC','ADC #$01','STA $0319,Y','LDA $075C','CLC','ADC #$01','STA $031B,Y',
              'LDA $076F','CMP #$03','BCS CompactHUDDone',
              'TYA','SEC','SBC #$05','TAY','LDX #$0C','LDA #$24','BlankAbsentPeach:',
              'STA $0334,Y','INY','DEX','BNE BlankAbsentPeach',
              'CompactHUDDone:','LDY $0300','LDA #$00','STA $0301,Y',
              'LDX #CompactHUDPacketsEnd-CompactHUDPackets','RTS','CompactHUDPackets:']
    for labels in ((0x16,0x15),(0x1D,0x19)):
        row=[]
        for column,label in enumerate(labels):
            # Keep coin11 for sprite zero. Odd coin23 uses a yellow 2x2
            # attribute quadrant with blank22, leaving both digits24/25
            # white. Dropping the cosmetic score dashes leaves two columns
            # of right margin without reducing any six-digit score.
            row += ([label,0,0,0,0,0,0,0x24,0x24,0x24,0x2E,0,0,0x24] if column==0 else
                    [label,0,0,0,0,0,0,0x24,0x2E,0,0,0x24])
        row += [1,0x28,1] if labels[0]==0x16 else [0,0,0]
        row += [0x24,0x24]
        lines += ['.db '+','.join(f'${v:02X}' for v in [0x20,0x41 if labels[0]==0x16 else 0x61,31]+row)]
    lines += ['.db $23,$C0,$08,$AA,$AA,$EA,$AA,$AA,$EA,$AA,$AA','CompactHUDPacketsEnd:']
    return '\n'.join(lines)+'\n'
