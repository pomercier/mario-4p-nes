"""Fair OAM priority without changing object state, sprite zero or OAMADDR."""

PRIORITY_SCHEDULE = 0xD3E3
PRIORITY_DMA = 0x63D2
PRIORITY_PENDING = 0x62D0


def assembly(independent_fireballs=True, full_descending=False, empty_fast_path=None,
             defer_column=False):
    lines=['.org $C000','ExchangePrioritySprites:',
           'LDA $6210','AND #$03','TAY','LDA SwapPlayerHigh,Y','PHA',
           'LDA SwapPlayerLow,Y','PHA','LDX $6211','RTS',
           'SwapPlayerHigh:','.db >(SwapPlayer0-1),>(SwapPlayer1-1),>(SwapPlayer2-1),>(SwapPlayer3-1)',
           'SwapPlayerLow:','.db <(SwapPlayer0-1),<(SwapPlayer1-1),<(SwapPlayer2-1),<(SwapPlayer3-1)']
    # Tall objects keep all three rows together. A completely masked FC/FC
    # prefix can stay at source while its two visible rows gain priority.
    # Sixteen-byte exchanges align with the last two player rows. Every sprite
    # remains in OAM; applying the same exchange twice restores the exact bytes.
    for player in range(4):
        lines += [f'SwapPlayer{player}:','LDA $6212','CMP #$10',
                  f'BNE SwapPlayer{player}Full','TXA','SEC','SBC #$08','TAX',
                  f'JMP SwapPlayer{player}Last16',f'SwapPlayer{player}Full:']
        for offset in range(24):
            if offset==8:lines += [f'SwapPlayer{player}Last16:']
            destination=0x20C+player*32+offset
            if offset in (15,23):
                # Preserve exact A/Y/NZ at either possible return boundary.
                lines += [f'LDA ${0x200+offset:04X},X',f'LDY ${destination:04X}',
                          f'STA ${destination:04X}','TYA',f'STA ${0x200+offset:04X},X']
            else:
                # The destination is absolute, so STY can store directly.
                # This removes TYA without changing any OAM byte or order.
                lines += [f'LDY ${0x200+offset:04X},X',f'LDA ${destination:04X}',
                          f'STA ${0x200+offset:04X},X',f'STY ${destination:04X}']
        lines += [f'SwapPlayer{player}Done:', 'RTS']
    lines += ['ExchangePriorityEnd:', '.org $C600','PrepareFairPriority:']
    if independent_fireballs:
        # The two original origins ($84/$FC) both have the sign bit set.
        # Enable the existing ascending allocator on the low-origin frames
        # of a fire-form scene. Keep one direction until cleanup finishes.
        lines += ['JSR $CC00','LDA $06DC']
        if full_descending:
            # A descending capacity of $100 starts at zero modulo 256.
            # The allocator compares the subtraction result to $84.
            lines += ['BIT $06DC', 'BVC OAMSeedReady', 'LDA #$00', 'OAMSeedReady:']
        lines += ['STA $074D','LDY #$00']
        if not full_descending:
            lines += ['BIT $06DC']
        lines += ['BVS OAMDirectionReady',
                  'LDA $E5','ORA $E6','ORA $0184','ORA $0185',
                  'CMP #$02','BCC OAMDirectionReady',
                  'LDA $E2','CMP #$01','BNE OAMDirectionReady',
                  'LDA $076F','CMP #$02','BCC OAMDirectionReady','LDY #$40',
                  'OAMDirectionReady:','STY $6240']
    lines += ['LDA $6213','BNE PriorityInactive',
              # Keep the half-rate schedule in loaded scenes. One extra phase
              # per eight frames is available for a single short object, funded
              # by exchanging four visible records instead of six padded ones.
              # Full-rate simulation and all allocated records stay unchanged.
              'LDA $09','LSR A','BCC PriorityFrameReady',
              'AND #$03','BNE PriorityInactive',
              # Spend the extra one-in-eight promotion only in a single-object
              # scene. Overflow exits too: arbitrary active flags cannot wrap
              # around and masquerade as exactly one active slot.
              'CLC','LDA $0F','ADC $10','BCS PriorityInactive',
              'ADC $11','BCS PriorityInactive','ADC $12','BCS PriorityInactive',
              'ADC $13','BCS PriorityInactive','ADC $14','BCS PriorityInactive',
              'CMP #$01','BNE PriorityInactive','PriorityFrameReady:',
              'LDA $E2','CMP #$01','BNE PriorityInactive',
              'LDA $E3','CMP #$03','BCC PriorityInactive',
              'LDA $076F','CMP #$02','BCS PriorityEligible',
              'PriorityInactive:','RTS','PriorityEligible:']
    if empty_fast_path == 'always':
        # The normal iterator visits all six slots and returns if each active
        # flag is zero. A union detects that same condition without a loop.
        lines += ['LDA $0F','ORA $10','ORA $11','ORA $12','ORA $13','ORA $14',
                  'BEQ PriorityInactive']
    lines += ['LDA $09','LSR A','AND #$07','CMP #$06','BCC PriorityIndexReady','SBC #$06',
              'PriorityIndexReady:','TAX','STX $6214']
    if empty_fast_path == 'first-slot':
        # An active starting slot goes straight to the same eligibility
        # checks as the iterator. The union pays off only when it is vacant.
        lines += ['LDA $0F,X','BNE PriorityProcessEnemy',
                  'LDA $0F','ORA $10','ORA $11','ORA $12','ORA $13','ORA $14',
                  'BEQ PriorityInactive','JMP PriorityNextEnemy']
    lines += ['PriorityFindEnemy:','LDA $0F,X','BEQ PriorityNextEnemy',
              'PriorityProcessEnemy:',
              # EA88 returns without drawing a waiting Piranha; EB then still
              # belongs to a previous object. Never promote that stale origin.
              'LDA $16,X','CMP #$0D','BNE PriorityDrawnEnemy',
              'LDA $3F,X','BMI PriorityDrawnEnemy',
              'LDA $0781,X','BNE PriorityNextEnemy','PriorityDrawnEnemy:',
              'LDY $6220,X','CPY #$84','BCC PriorityNextEnemy',
              'LDA $16,X','CMP #$2E','BNE PrioritySixSprites',
              'LDA #$10','STA $6212','CPY #$F1','BCS PriorityNextEnemy',
              'LDA $0200,Y','AND $0208,Y','JMP PriorityClipReady',
              'PrioritySixSprites:','CPY #$E9','BCS PriorityNextEnemy',
              # Fully transparent padding stays at its original source; only
              # the four visible records need priority and later restoration.
              'LDA $0201,Y','CMP #$FC','BNE PriorityTallObject',
              'LDA $0205,Y','CMP #$FC','BNE PriorityTallObject',
              'LDA $0200,Y','AND $0204,Y','CMP #$F0','BCC PriorityTallObject',
              'LDA $0202,Y','BMI PriorityTallObject',
              'TYA','CLC','ADC #$08','TAY','LDA #$10','STA $6212',
              'LDA $0200,Y','AND $0208,Y','JMP PriorityClipReady',
              'PriorityTallObject:','LDA $09','AND #$01','BNE PriorityDone',
              'LDA #$18','STA $6212',
              # An entirely clipped object cannot benefit from higher priority.
              'LDA $0200,Y','AND $0208,Y','AND $0210,Y',
              'PriorityClipReady:','CMP #$F0','BCS PriorityNextEnemy','TYA','JMP PriorityEnemyFound',
              'PriorityNextEnemy:','INX','CPX #$06','BCC PriorityNoWrap','LDX #$00',
              'PriorityNoWrap:','CPX $6214','BEQ PriorityDone','JMP PriorityFindEnemy','PriorityDone:','RTS',
              'PriorityEnemyFound:','STA $6211','TAX',
              # In three-player mode the fourth player's reserved records
              # are free: promote the enemy there without displacing an actor.
              'LDA $076F','CMP #$02','BNE PriorityRotateLivingPlayer',
              'LDA #$03','BNE PriorityVictimReady',
              'PriorityRotateLivingPlayer:','LDA $09','LSR A',
              # Extra phases are always 8k+1: use k, not (09>>1), so the
              # additional scanline contention is shared by all four actors.
              'BCC PriorityVictimIndex','LSR A','LSR A',
              'PriorityVictimIndex:','AND #$03',
              'PriorityVictimReady:','STA $6210',
              f'JSR ${PRIORITY_SCHEDULE:04X}' if defer_column else 'JSR ExchangePrioritySprites',
              'LDA #$01','STA $6213','RTS']

    return '\n'.join(lines)+'\n'


def column_schedule():
    """Defer OAM exchange only beside one literal 26-byte terrain column."""
    return f""".org ${PRIORITY_SCHEDULE:04X}
    LDA $0768
    CMP #$06
    BNE ImmediatePriority
    LDA $6103
    CMP #$9A
    BNE ImmediatePriority
    LDA $611E
    BNE ImmediatePriority
    INC ${PRIORITY_PENDING:04X}
    RTS
ImmediatePriority:
    JMP $C000
"""


def deferred_dma():
    """Apply the same reversible CPU-side exchange just before native DMA."""
    return f"""    .pad ${PRIORITY_DMA:04X}, $EA
    LDA ${PRIORITY_PENDING:04X}
    BEQ PriorityTransfer
    PHP
    TYA
    PHA
    DEC ${PRIORITY_PENDING:04X}
    LDA #$03
    STA $C000
    JSR $C000
    JSR $F5E8
    PLA
    TAY
    PLP
PriorityTransfer:
    LDA #$02
    STA $4014
    JMP $FE58
"""
