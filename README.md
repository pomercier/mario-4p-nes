# Mario 4P · NES

![Mario 4P arcade artwork with a cartridge and four color-coded controllers](docs/media/arcade.png)

[Engine notes](docs/engine.md) · [Hardware and roadmap](HARDWARE.md) · [Changelog](CHANGELOG.md) · [Contributing](CONTRIBUTING.md) · [Rights](LEGAL.md)

Four people play together as Mario, Luigi, Toad, and Peach, each with small, super, and fire forms. The original Super Mario Bros. sets the standard for physics, interactions, graphics, sound, and pacing. The project targets a stock NES with Four Score and preserves the objects, projectiles, and collisions.

## Current checkpoint

| | |
| --- | --- |
| Frozen stable milestone | **V67** · `92e05c0bbed88a46fbc9718373b8d08d75c218d8b269951eab308eecf33f7c49` (949 misses on 192 main scenes; prior frozen baseline **V66** at 999 main / 1,856 across 336 scenes, `8f77126afbf47dad67d2c47b12deada941974f3dbc1417b3cd4191879e292a00`) |
| Full 192-scene experimental milestone | **Wave 2D** · `f2b35c20c4e3fbbeb6e19a167f78a26aaba8dbba9292ebda3cce4f91d5f82746` (35 misses on 192 main scenes, 180/192 zero-miss, max streak 3; 27 misses on 48 world staggered) |
| Latest experimental prototype (210-scene targeted + staggered) | **Wave 3D-A** · `4a5787d39bd602603b7617fc575b77b3d667fdf385904f9d34fee5f87d42c126` (10 misses on 66 targeted residual scenes + 9 world / 4 holdout / **0 unseen** on 48-scene staggered suites = **23 misses across 210 measured scenes**; 7/7 solo match; full 192/336-scene confirmation pending) |
| Historical incremental update | [V65 xdelta release](https://github.com/pomercier/mario-4p-nes/releases/tag/v65) · Requires the exact local V63 build |
| Players | P1 Mario · P2 Luigi · P3 Toad · P4 Peach |
| Hardware target | NTSC NES · Four Score · VRC6b / mapper 26 · 64 KiB PRG · 256 KiB CHR (stock clock, no frameskip, 8-sprite scanline limit) |
| Active work | Eliminate the remaining 23 misses (12 pure-CPU firebar/projectile/enemy frames + ~11 swap fallbacks), complete full 192/336-scene Release Candidate 1.0 confirmation, consolidate toward a pair-free 4P architecture, and run physical NTSC NES hardware testing |

## Gameplay and hardware

Mario, Luigi, Toad, and Peach each read their own controller and have their own score, life count, forms, and fireballs. Two player pairs share the level, enemy and platform interactions, and transitions. The V67 controller-only replay clears 1-1 through 2-1 in four-player mode and enters 2-2. All benchmark measurements are emulator-verified on stock NTSC timings in FCEUX; real physical validation on a stock NTSC NES, Four Score, and a compatible VRC6b mapper-26 cartridge remains open / pending. Tests use the stock clock, no overclock, no frameskip, and the PPU's eight-sprites-per-scanline limit. [Hardware checklist](HARDWARE.md)

## Inside the engine

![Four Score input feeds the CPU, player contexts and world collisions. Actor results feed graphics and frame output.](docs/media/engine.png)

Resident collision rectangles keep player identities stable across pair swaps. Each pass reuses the original collision and movement routines where possible. The graphics path selects CHR banks and prepares OAM for the PPU. Award and hazard events feed the APU queues.

The experimental Waves 1–3 migrate the engine from a 2-player core run twice via full-state swapping toward a **native resident 4-player NES engine** on stock NTSC hardware. Key architectural blocks include WRAM-resident unified player drawing (`wram-fast-draw`) and geometry/terrain (`wram-fast-terrain`), resident Toad and Peach physics, projectiles/bubbles, and enemy pre-filtering, unified Bank-1 Mario and Luigi physics, inline walking Goomba handling, and Bank-2/3 cold terrain and clip handlers. Together these cut `SwapPairs` context swaps dramatically (2,465 instrumented calls across all 192 scenes in Wave 2D, and −83.3% calls from 293 to 49 on the heaviest residual stages between Wave 3C2 and Wave 3D-A), driving toward zero avoidable swaps and a pair-free 4P architecture.

![Animated diagram of each owner’s two fireball slots and the four stages of a projectile update.](docs/media/projectile-flow.gif)

Both pairs share a fixed-gravity movement core. Toad and Peach update their projectiles directly in cartridge RAM and call the shared native enemy reaction on contact.

## Development timeline

![Six arcade-style checkpoints showing the engine's evolution from V12 through V67](docs/media/timeline.png)

| Versions | Milestone |
| --- | --- |
| V12–V19 | Four-player foundations, correctly ordered counters, independent shots, and the first 32-level benchmarks. |
| V21–V28 | Busy-scene interactions, sprite allocation, and projectile collision handling. |
| V31–V37 | Engine reference measurements, eliminations, moving platforms, and midair transformations. |
| V39–V41 | Reset visuals, spring contacts, graphics selection, and the cooperative replay into World 2. |
| V44–V45 | Wider performance coverage and shared pipe exits. |
| V47 | Batched underwater bubble rendering and the compact intermission HUD fix. |
| V48 | Solo Game Over matches the native terminal task. The comparison tracks both NES frames and engine ticks. |
| V49 | Resident player hitboxes, faster terrain and enemy processing, and preserved awards during a death reload. |
| V50 | Grouped sprite rows for a costly animation pose and cheaper underwater processing. |
| V51–V52 | Faster water and projectile dispatch, a faithful solo attract camera, and the recovered 1-Up cue. |
| V53–V54 | Resident projectile updates, smaller bubble-mask paths, and batched firebar geometry. |
| V55 | Resident coin digits and controller edges, shorter enemy passes, and streamed custom sprite rows. |
| V56 | Fused enemy coordinates and clipping, faster player edges, and a shared projectile movement core. |
| V57 | Grouped second-pair drawing and state exchange, and reuse of enemy visibility in collision setup. |
| V58 | Resident 100-coin life tallies for all four players. |
| V59 | Direct player poses, shared firebar geometry and contact dispatch, expanded terrain handling, and resident shot allocation. |
| V60 | Signed firebar coordinates and a shared final position for bubble motion and rendering. |
| V61 | Shared enemy geometry, batched sprite writes, and physical spring countdowns and impulses. |
| V62 | Physical player horizontal subpixels with separate native player movement dispatch. |
| V63 | Shared clipping and firebar geometry, cheaper terrain classification, and collision-phase projectile updates. |
| V64 | Physical player vertical subpixels and a direct second-pair gameplay draw entry. |
| V65 | Batched second-pair input and palette service, with a generated descending projectile collision scan. |
| V66 | Shared projectile clipping, direct bubble sprite writes, and generated firebar amplitude lookups. |
| V67 | Grouped native projectile pass in one PRG bank, faster nonwrapped box overlap, and streamlined enemy contact entry. |
| Wave 1BC | Intermediate WRAM-resident unified player rendering (`--wram-fast-draw`): 368 misses on 192 scenes, 186 misses on 48-scene staggered world. |
| Wave 1D | WRAM-resident draw + terrain reference: 173 misses on 192 main scenes (175/192 zero-miss, max streak 9), 136 on 48-scene staggered world, 7/7 solo parity. |
| Wave 2B | First experimental WRAM-resident Pair-B engine prototype: 89 misses on 192 main scenes, 28 on 48-scene staggered world. |
| Wave 2C | Resolved Pair-B fallback regressions: 36 misses on 192 main scenes (180/192 zero-miss) and 26 on 48-scene staggered world. |
| Wave 2D | Latest full 192-scene experimental milestone: 35 misses on 192 main scenes (180/192 zero-miss, max streak 3, 14,963.73 avg cy, 2,465 instrumented `SwapPairs` calls) and 27 on 48-scene staggered world. |
| Wave 3C2 | Native resident engine wave (210-scene targeted + staggered suite): 19 misses on 66 residual scenes (all 11 non-zero Wave 2D stages), 13 world / 6 holdout / 0 unseen = 38 total; 4,096/4,096 firebar oracle match; 7/7 solo parity. |
| Wave 3D-A | Latest verified experimental prototype (210-scene targeted + staggered suite): 10 misses on 66 targeted residual scenes (61/66 zero-miss), 9 world / 4 holdout / 0 unseen = 23 total across 210 scenes; −83.3% `SwapPairs` calls vs Wave 3C2 on heaviest residual stages (293 → 49); 7/7 solo parity. |

## Frame timing

![Missed updates in 192 matched NTSC scenarios, from 4,426 in V41 to 949 in V67, 173 in Wave 1D, and 35 in Wave 2D. The longest streak falls from 186 in V48 to 29 in V67, 9 in Wave 1D, and 3 in Wave 2D.](docs/media/cadence.png)

All timing results below are emulator-verified on stock NTSC timings in FCEUX (no overclock, no frameskip, stock 8-sprite scanline limit). Full 192-scene main benchmarks and 210-scene targeted residual + staggered suites are tracked separately:

**Full 192-scene matched NTSC benchmark** (32 levels × 3 forms × 2 controller patterns):

- **Frozen baselines**: **V41** misses **4,426 updates**; **V66** misses **999 updates** on 192 main scenes (plus 495 world / 299 holdout / 63 unseen = **1,856 misses across 336 scenes**); **V67** (latest frozen stable milestone) misses **949 updates** on 192 main scenes (max streak **29**).
- **Wave 1D**: **173 misses** on 192 main scenes (**175/192** zero-miss, max streak **9**, 0 regressions vs V66) and **136 misses** on the 48-scene staggered world suite.
- **Wave 2C**: **36 misses** on 192 main scenes (**180/192** zero-miss) and **26 misses** on the 48-scene staggered world suite.
- **Wave 2D (latest full 192-scene experimental milestone)**: **35 misses** on 192 main scenes (-99.2% vs V41, -96.5% vs V66, -96.3% vs V67, -79.8% vs Wave 1D), with **180/192** scenes at 0 misses, mean **14,963.73 cy**, P99 **25,666 cy**, max **35,213 cy**, max streak **3**, **2,465** instrumented `SwapPairs` calls, and **27 misses** on the 48-scene staggered world suite.

**Targeted 66-scene residual + 144-scene staggered verification (210 measured scenes — not yet full 192-scene)**:

- **Wave 3C2**: **19 misses** across the 66 targeted residual scenes covering all 11 remaining non-zero stages from Wave 2D, plus **13** world / **6** holdout / **0** unseen across the three 48-scene staggered suites = **38 total misses across 210 scenes**; **4,096/4,096** firebar oracle equivalence; **7/7** solo sequences matching `smb.nes` (0 diffs).
- **Wave 3D-A (latest verified experimental prototype)**: **10 misses** across the 66 targeted residual scenes (**61/66** zero-miss: 8-1 fire 3, 3-2 super 3, 5-4 fire 2, 3-1 fire 1, 7-2 fire 1), **9 misses** on 48 world staggered (**45/48** zero-miss, 48/48 `world_state_identical=True`), **4 misses** on 48 holdout staggered (**47/48** zero-miss, 48/48 `world_state_identical=True`), and **0 misses** on 48 unseen staggered (**48/48** zero-miss, 48/48 `world_state_identical=True`) — **23 total misses across 210 measured scenes**, **7/7** solo vs `smb.nes` with 0 diffs (`ready_after_start=160`), and **−83.3%** `SwapPairs` calls vs Wave 3C2 on the heaviest residual stages (293 → 49).

[Timing data](docs/frame-timing.csv) · [Streak data](docs/frame-streak.csv)

## Original input and historical updates

The V67 cumulative patch targets the 40,976-byte Super Mario Bros. (World) image with its specific 16-byte NES 2.0 header. The original SHA-256 is `0b3d9e1f01ed1668205bab34d6c82b0e281456e137352e4f36a9b2cfa3b66dea`. The cumulative patch remains local while permissions for the supplied base patch are unresolved. The historical V65 incremental update uses V63 as its base. [Historical V65 update and instructions](https://github.com/pomercier/mario-4p-nes/releases/tag/v65)

## Known limitations

**Wave 3D-A is an experimental prototype measured on 210 scenes (66 targeted residual + 144 staggered), not yet full 192-scene / 336-scene confirmed**; **Wave 2D** remains the latest full 192-scene experimental milestone, and **V67** remains the latest frozen stable milestone. Open work covers eliminating the last **23 misses** in the 210-scene suite (12 pure-CPU firebar/projectile/enemy frames + ~11 remaining swap fallbacks), running full 192-scene and 336-scene confirmation for Release Candidate 1.0, consolidating the native resident engine toward zero avoidable swaps / a pair-free 4P architecture, extending continuous controller-only replay coverage across all 32 levels, verifying hardware 8-sprite scanline contention and unverified simultaneous audio edge combinations, and completing **real physical NTSC NES + Four Score + VRC6b hardware testing** (all current checks are emulator-verified only). [Hardware and roadmap](HARDWARE.md)

## Build status

- **Latest frozen stable milestone**: **V67** (`92e05c0bbed88a46fbc9718373b8d08d75c218d8b269951eab308eecf33f7c49`) — 949 misses on 192 main scenes.
- **Latest full 192-scene experimental milestone**: **Wave 2D** (`f2b35c20c4e3fbbeb6e19a167f78a26aaba8dbba9292ebda3cce4f91d5f82746`) — 35 misses on 192 main scenes (180/192 zero-miss, max streak 3), 27 on 48 world staggered.
- **Latest verified experimental prototype**: **Wave 3D-A** (`4a5787d39bd602603b7617fc575b77b3d667fdf385904f9d34fee5f87d42c126`) — 23 misses across 210 measured scenes (10 on 66 targeted residual + 9 world / 4 holdout / 0 unseen on 48-scene staggered suites; full 192/336-scene confirmation pending).

All builds and patches stay local while the supplied base patch’s redistribution terms are reviewed; the public V65 incremental update remains available from V63. [Rights and acknowledgements](LEGAL.md)
