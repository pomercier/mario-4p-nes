# v1.1.1 validation record — 2026-12-11

The maintainer's physical NES playtest of v1.1.0 identified a stuck warp vine exit in World 4-2 (P1 Peach, P2 Mario) and abnormal Spiny graphics/flickering in World 4-1. Both failures were reproduced and corrected using controlled FCEUX scenarios. Physical confirmation of v1.1.1 remains pending.

Output SHA-256: `8f7f58dca0eeef379575644e87ead4d9fbd5494601fb02a76480edad8d44db5c`.

| Automated checks on v1.1.1 | Result |
| --- | ---: |
| World 4-2 genuine vine bump, climb, room entrance and resumed controls | 64/64 old PPU; 64/64 new PPU; 16/16 standard controllers |
| World 4-1 controlled native Spiny/egg drawing and OAM DMA | 64/64 old PPU; 64/64 new PPU; 16/16 standard controllers |
| Missing or overwritten Spiny records / incorrect original patterns | 0 / 0 (1,019,520 checked records) |
| Additional 64 warp tests per character form (Small, Super, Fire) | 192, preserving forms, lives, scores and coins |
| Selector/HUD/pause regression | 144 assignments; 420 active-controller checks |
| Native time bonus | 768 awards; no absent-player credit |
| Matched stock-NTSC timing scenarios | 810, zero missed updates |
| Peak sampled CPU cycles | 29,752 |
| Matched actor and enemy/projectile traces | All 10 timing suites |

The targeted vine fixture positions the party near the genuine World 4-2 vine block through the native area loader, then runs the actual block bump, vine generation and climbing routines. A successful run must enter the destination room (not just observe the destination pointer), finish both entrance tasks, retain all selected lives, and restore independent controller motion. The new PPU and standard-controller tests stagger the climbing inputs. The Spiny fixture places five native objects at three heights and tests their walking and egg animation states. It compares OAM ownership and final DMA records, and reads actual PPU patterns against the original input. It is not a full campaign playthrough.

The NES can display only eight sprites on any scanline. Legitimate flicker can still occur where actors and enemies compete for that limit; the fix removes avoidable OAM overwrites and incorrect tiles, not the hardware limit.

## Reproduce the new checks

```sh
python3 build.py original.nes --output-dir build
ORIGINAL_ROM="$PWD/original.nes" python3 tools/audit_runtime.py --rom build/Mario_4P.nes --players 4 --ppu old --script tests/warp_spiny.lua --timeout 180 --stall-timeout 30
ORIGINAL_ROM="$PWD/original.nes" VINE_CLIMB_STAGGER=12 python3 tools/audit_runtime.py --rom build/Mario_4P.nes --players 4 --ppu new --script tests/warp_spiny.lua --timeout 180 --stall-timeout 30
ORIGINAL_ROM="$PWD/original.nes" SELECTOR_MAX_PORTS=2 VINE_CLIMB_STAGGER=12 python3 tools/audit_runtime.py --rom build/Mario_4P.nes --players 2 --fourscore 0 --ppu old --script tests/warp_spiny.lua --timeout 90 --stall-timeout 30
```

Repeat the new-PPU test with `WARP_ONLY=1 VINE_FORM=0`, `1` or `2` to check each form and its retained score/coin data. The source-only reconstruction, native Xdelta3 decoder, and Web VCDIFF decoder produce identical bytes.

## Earlier release and regression checks

### v1.1.0 validation record — 2026-12-10

The maintainer tested the identified v1.1.0 cartridge image on a real Nintendo NES and initially reported that everything appeared to work. The later findings above supersede that observation. This is a physical playtest, not an exhaustive physical permutation test.

Output SHA-256: `2392d8157fd6afecdc0da028de675b970efc16c8a149c6e004f020ea5cf8b9f3`.

| Automated FCEUX checks | Result |
| --- | ---: |
| Ordered character/controller assignments, old and new PPU | 64/64 each |
| Without Four Score, 1–2 players | 16/16 |
| Active controller pause/resume and actor fixtures | 420 |
| Gameplay sprite checks | 1,686 |
| Native time bonus events | 768 |
| Menu stress frames | 40,000 |
| Matched stock-clock timing scenarios | 810, zero missed updates |
| Peak sampled CPU cycles | 29,752 |
| Original Mario solo replay comparisons | 7/7; all 4,138 trace rows match |

All 12 identity/form walk combinations passed. Native timer expiration passed for Toad, Peach and both extra-pair orders. Tests used stock NTSC clock and the eight-sprites-per-scanline limit. Complete campaign replay is outside this selector-focused validation.

## Reproduce

Use your verified original ROM and build with `python3 build.py original.nes --output-dir build`. FCEUX and Lua are required only for emulator testing.

```sh
SELECTOR_FIXTURES=1 SELECTOR_GAME_OVER=1 python3 tools/audit_runtime.py --rom build/Mario_4P.nes --players 4 --ppu old --script tests/character_selection.lua --timeout 260 --stall-timeout 30
```

Repeat for the new PPU and for standard controllers (SELECTOR_MAX_PORTS=2, --fourscore 0). Use SELECTOR_BONUS_ONLY=1 for the 64 controlled native bonus fixtures. The test includes known-good portrait checksums; no external reference capture is required.

On real hardware, use a compatible mapper-26 / VRC6b cartridge setup. Four Score is optional for one or two players, required for three or four. No overclocking.
