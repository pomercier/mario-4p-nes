# v1.1.0 validation record — 2026-12-10

The maintainer tested the identified v1.1.0 cartridge image on a real Nintendo NES and reported that everything appeared to work. This is a physical playtest, not an exhaustive physical permutation test.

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
