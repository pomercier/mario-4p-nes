"""Retain physical ownership and initialize entrances from the native pair."""
import re

def assembly(cartridge_ram=True,player_source='',resident_player_boxes=False):
    lines=['.org $CE00','InitializeExtraPair:']
    if cartridge_ram:lines += ['SEC','JSR $CD00']
    lines += ['LDA $0184','PHA','LDA $0185','PHA',
              'LDX #$03','SaveExtraCounters:','LDA $01AE,X','PHA','DEX','BPL SaveExtraCounters',
              'LDA #$00','LDX #$49','ClearExtraPair:','STA $0170,X','DEX','BPL ClearExtraPair',
              'LDX #$00','RestoreExtraCounters:','PLA','STA $01AE,X','INX','CPX #$04','BNE RestoreExtraCounters',
              'PLA','STA $0185','PLA','STA $0184',
              'LDA #$04','STA $01C8','LDA #$24','STA $01C9','LDA #$44','STA $01CA','LDA #$64','STA $01CB',
              'LDA #$00','STA $01CC','STA $01CD','STA $01CE','STA $01CF',
              'LDA #$01','STA $623C','RTS',
              '.org $D000','InitializeExtraEntrance:']
    # Hook_Task2End runs before native actor initialization. Defer until A
    # has actually executed it, then copy its entrance animation and physics.
    # Physical rewards/forms and controller/sprite identity belong to B.
    keep={0xE5,0xE6,0x075A,0x075B,0x075E,0x075F,0x07ED,0x07EE,0x07F3,0x07F4,
          0x01C8,0x01C9,0xE0,0xE1,0x06F6,0x06F7,0x03C3,0x03C4}
    pairs=[(int(a,16),int(b,16)) for a,b,_,_ in re.findall(
        r'LDA \$([0-9A-F]+)\s+LDY \$([0-9A-F]+)\s+STA \$([0-9A-F]+)\s+STY \$([0-9A-F]+)',player_source)]
    assert pairs,'Player context is required to initialize native entrances'
    for native,extra in pairs:
        if native in keep or (extra>=0x6000 and not cartridge_ram):continue
        if resident_player_boxes:
            from resident_player_boxes import native_box_dest
            extra = native_box_dest(extra)
        lines += [f'LDA ${native:04X}',f'STA ${extra:04X}']
    for index in range(2):
        lines += ['SEC',f'LDA ${0x17E+index:04X}','SBC #$08',f'STA ${0x17E+index:04X}',
                  f'LDA ${0x17C+index:04X}','SBC #$00',f'STA ${0x17C+index:04X}']
    lines += ['LDA $03C3','ORA #$02','STA $018C','STA $018D',
              'LDA #$00','STA $623C','RTS']
    return '\n'.join(lines)+'\n'
