"""Draw the selected extra characters with the same native title renderer."""
import re

def assembly(player_source,extended=True,resident_player_boxes=False,latch_attract_camera=False):
    pairs=[(int(a,16),int(b,16)) for a,b,_,_ in re.findall(
        r'LDA \$([0-9A-F]+)\s+LDY \$([0-9A-F]+)\s+STA \$([0-9A-F]+)\s+STY \$([0-9A-F]+)',player_source)]
    lines=['.org $DA80','DrawSelectedPlayers:','JSR $DE80','JSR $DE9A','JSR $F0D9',
           'LDA $E2','BEQ MenuPlayerMode','CMP #$02','BNE MenuPlayerDone',
           'LDA $076F','CMP #$02','BCC MenuPlayerDone','JSR $C000','JSR $F0D9','JSR $C000',
           'MenuPlayerDone:','RTS','MenuPlayerMode:']
    if latch_attract_camera:
        # The solo draw just resolved player 1. A flicker/hidden frame
        # leaves the original rendered-X latch intact.
        lines += ['LDA $076F','BNE MenuCameraReady','LDA $075A','BMI MenuCameraReady',
                  'LDA $0798','BEQ LatchMenuCamera','LDA $09','LSR A','BCS MenuCameraReady',
                  'LatchMenuCamera:','LDA $03AD','STA $0755','MenuCameraReady:']
    lines += ['LDY #$44','JSR $F0CF','LDY #$64','JSR $F0CF',
              'LDA $076F','CMP #$02','BCS MenuExtraPlayers','RTS','MenuExtraPlayers:']
    # Preview state is separate from active players. Physical OAM origins must
    # remain 04/24/44/64 for the renderer to select the right tiles and banks.
    for native,extra in pairs:
        if native in (0x1C8,0x1C9) or (extra>=0x6000 and not extended):continue
        if resident_player_boxes:
            from resident_player_boxes import native_box_dest
            extra = native_box_dest(extra)
        lines += [f'LDA ${native:04X}',f'STA ${extra:04X}']
    # Native Mario/Luigi stand 24 pixels apart. Put the next pair 48
    # pixels farther right, keeping eight clear pixels between 16px actors.
    lines += ['LDA #$02','STA $01AE','LDA $076F','CMP #$03','LDA #$FF',
              'BCC MenuFourthLifeReady','LDA #$02','MenuFourthLifeReady:','STA $01AF',
              'LDA $8B','CLC','ADC #$30','STA $017E','LDA $6F','ADC #$00','STA $017C',
              'LDA $8C','CLC','ADC #$30','STA $017F','LDA $70','ADC #$00','STA $017D',
              'JSR $C000','JSR $F0D9','JMP $C000']
    return '\n'.join(lines)+'\n'
