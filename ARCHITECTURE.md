# Mario 4P architecture

`build.py` calls [the CLI](src/mario4p/cli.py). [The builder](src/mario4p/builder.py)
checks the input cartridge before invoking ASM6f. [The mapper seed](src/mario4p/mapper.py)
extracts the native PRG, CHR, reset and area data from that cartridge and
checks that every region has a source or a reserved linker write.

[The linker](src/mario4p/linker.py) installs the fixed engine, intermediate
PRG bank payloads, native call sites and resident WRAM workers. [The image
writer](src/mario4p/image.py) checks the expected preimage or reserved
range for native call-site writes. [The distribution module](src/mario4p/distribution.py)
uses xdelta3 only after a successful assembly and checks its decode.

## Where to make changes

| Responsibility | Source |
| --- | --- |
| Fixed-bank game dispatch | [stage3_runtime.asm](src/stage3_runtime.asm) |
| Four-controller inputs and reset | [mapper_bank0.asm](src/mapper_bank0.asm), [mapper_boot.asm](src/mapper_boot.asm) |
| Actor movement and native layout | [native_players.py](src/native_players.py), [mapper_player.asm](src/mapper_player.asm) |
| Platform contacts and ropes | [mapper_platform.asm](src/mapper_platform.asm), [balance_rope.asm](src/balance_rope.asm) |
| Opposite-lift weight and actor selection | [balance_platform.asm](src/balance_platform.asm), [balance_shared.asm](src/balance_shared.asm) |
| Enemy and projectile updates | [mapper_enemies.asm](src/mapper_enemies.asm), [resident_fireballs.py](src/resident_fireballs.py) |
| Native cartridge relocation rules | [original_cartridge.py](src/original_cartridge.py), [native_relocations.py](src/native_relocations.py) |
| Character graphics and CHR layouts | [character_graphics.py](src/character_graphics.py), [chr_layout.py](src/chr_layout.py) |
| Resident rendering, physics and score workers | [wram_link.py](src/mario4p/wram_link.py), [wram_pairb.py](src/wram_pairb.py) |
| Character selection, controller and HUD bindings | [character_select.py](src/mario4p/character_select.py), [character_selection.asm](src/character_selection.asm), [character_selection_hud.asm](src/character_selection_hud.asm) |
| Checksums and Web release staging | [prepare_release.py](tools/prepare_release.py), [check_repository.py](tools/check_repository.py) |

## Mapper and timing

The base VRC6b engine maps eight 8 KiB PRG banks; v1.1.0 expands PRG to sixteen 8 KiB banks for the character selector, with the native fixed bank mirrored at the end. Banks 4 and 5 hold the main program in
the lower CPU windows. Bank 6 is the ordinary switchable bank at
`$C000`. Banks 1–3 share that window for player and graphics workers.
Bank 7 is fixed at `$E000`. Cartridge WRAM spans `$6000–$7FFF` and holds
resident code, projectile state and the terrain upload queue. Every worker
that switches a bank must return with the bank expected by its caller.
CHR allocations are linked from 256 KiB of cartridge CHR.

The balance rope queue appends two-tile nametable packets to the native
buffer at `$0300`. Its fixed entry at `$D601` returns the drawable-row
decision in carry. Crossing a bank, page or NMI boundary can change the
stock NTSC timing. Run the affected emulator oracles whenever linked
machine code changes.

## Validation and staging

Run `python -m unittest discover -s tests -p 'test_*.py'` for format,
integrity and allocation tests. Run `python tools/prepare_release.py
original.nes build/release-stage` to reproduce the patch, browser manifest
and checksum list from the same build. The ROM is a local input.

### Shared vine rooms and Spiny rendering

PRG bank 9 holds cold shared-room transitions (`src/warp_room.asm`): a single vine initializer serves both actor pairs, and the room selector is cleared only after every living actor finishes the entrance. `src/spiny_display.asm` uses reserved Bank 3 space to select the existing ascending OAM allocator in World 4-1 on frames that would otherwise recycle the same enemy window. `src/original_cartridge.py` supplies original Spiny CHR tiles to the fixed page and all generated layouts. The stock sprite limit remains intact.

### Controller-ordered presentation

The inverse identity-to-controller map remains the input-routing authority. The selector prebinds a forward port map and per-identity VRAM destination bytes in resident WRAM; native decimal producers read unchanged identity-owned values. Cold Bank 9 display workers refresh HUD labels, fields and life counts. Life portrait Y positions follow the controller map, and reserved CHR banks $FE/$FF are independent of gameplay layouts. A neutral intermission palette gate preserves stable portrait colors and lets the existing cache restore gameplay forms. The flagpole-only pose adapter changes presentation, not actor physics. In v1.1.3, `src/flag_graphics.py` defines twelve dedicated seated-grip frames; `src/flagpole_pose.asm` selects the scripted phase and `src/flag_pose_bind.asm` binds its logical CHR ID through a resident helper while restoring native OAM geometry. All four physical layouts and the two portrait banks remain intact.
