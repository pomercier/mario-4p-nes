# Mario 4P · NES

![Mario 4P arcade artwork with a cartridge and four color-coded controllers](docs/media/arcade.png)

[Engine notes](docs/engine.md) · [Hardware and roadmap](HARDWARE.md) · [Changelog](CHANGELOG.md) · [Contributing](CONTRIBUTING.md) · [Rights](LEGAL.md)

Four people play together as Mario, Luigi, Toad, and Peach, each with small, super, and fire forms. The original Super Mario Bros. sets the standard for physics, interactions, graphics, sound, and pacing. The project targets a stock NES with Four Score and preserves the objects, projectiles, and collisions.

## Current checkpoint

| | |
| --- | --- |
| Frozen local release | **V66** (999 misses on 192 scenes; **V67** checkpoint at 949 misses, `92e05c0bbed88a46fbc9718373b8d08d75c218d8b269951eab308eecf33f7c49`) |
| Clean benchmark reference | **Wave 1D** · `5ce02035c1aa6ebb0228bc02d07d307a99bf8bc42069f442cd5bb1b37fb29a65` (173 misses, 0 regressions vs V66, 7/7 solo match) |
| Experimental prototype | **Wave 2B** (not a frozen stable V68 release) · `4722af7cc5c51067f72d26ab4ad6b2a8e40163c1c76ab9fb26949f0e8bac0565` (89 misses, 8 local regressions vs Wave 1D) |
| Historical incremental update | [V65 xdelta release](https://github.com/pomercier/mario-4p-nes/releases/tag/v65) · Requires the exact local V63 build |
| Players | P1 Mario · P2 Luigi · P3 Toad · P4 Peach |
| Hardware target | NTSC NES · Four Score · VRC6b / mapper 26 · 64 KiB PRG · 256 KiB CHR (stock clock, no frameskip, 8-sprite scanline limit) |
| Active work (**Wave 2C**) | Eliminate platform, low-ceiling, and false-victory fallbacks, fix boot WRAM copy timing, and move toward zero `SwapPairs` and zero missed updates |

## Gameplay and hardware

Mario, Luigi, Toad, and Peach each read their own controller and have their own score, life count, forms, and fireballs. Two player pairs share the level, enemy and platform interactions, and transitions. The V67 controller-only replay clears 1-1 through 2-1 in four-player mode and enters 2-2. All benchmark measurements are emulator-verified on stock NTSC timings in FCEUX; real physical validation on a stock NTSC NES, Four Score, and a compatible VRC6b mapper-26 cartridge remains open / pending. Tests use the stock clock, no overclock, no frameskip, and the PPU's eight-sprites-per-scanline limit. [Hardware checklist](HARDWARE.md)

## Inside the engine

![Four Score input feeds the CPU, player contexts and world collisions. Actor results feed graphics and frame output.](docs/media/engine.png)

Resident collision rectangles keep player identities stable across pair swaps. Each pass reuses the original collision and movement routines where possible. The graphics path selects CHR banks and prepares OAM for the PPU. Award and hazard events feed the APU queues.

WRAM-resident unified player rendering (`wram-fast-draw`), WRAM-resident geometry/terrain (`wram-fast-terrain`), and the experimental **WRAM-resident Pair-B 4-player engine** execute Toad and Peach natively at their physical addresses for physics, terrain, projectiles/bubbles, enemy pre-filtering, rendering, and post-draw services. This substantially reduces `SwapPairs` context swapping in normal gameplay, moving from a 2-player engine run twice via full-state swapping toward a true resident 4-player NES engine on stock NTSC hardware.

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
| Wave 1D | Clean benchmark reference (`wram-fast-draw` + `wram-fast-terrain`): 173 misses on 192 scenes (0 regressions vs V66, max streak 9), 136 on 48-scene staggered world, 7/7 solo parity. |
| Wave 2B | Experimental WRAM-resident Pair-B engine prototype: 89 misses on 192 scenes, 28 on 48-scene staggered world; 8 local regressions vs Wave 1D under active resolution in Wave 2C. |

## Frame timing

![Missed updates in 192 matched NTSC scenarios, from 4,426 in V41 to 173 in Wave 1D (clean reference) and 89 in Wave 2B (experimental prototype). The longest streak falls from 186 in V48 to 9 in Wave 1D and 11 in Wave 2B.](docs/media/cadence.png)

All timing results below are emulator-verified on stock NTSC timings in FCEUX (no overclock, no frameskip, stock 8-sprite scanline limit):

- **Frozen / versioned baselines**: V66 misses **999 updates** (495 on the 48-scene staggered world); V67 misses **949 updates**.
- **Wave 1BC (`--wram-fast-draw` intermediate checkpoint)**: **368 misses** on 192 scenes and **186 misses** on the 48-scene staggered world.
- **Wave 1D (latest clean main-benchmark reference)**: **173 misses** (-82.7% vs V66, -96.1% vs V41), with **175/192** scenes at 0 misses, max consecutive streak **9**, mean **17,578.20 cy**, P95 **24,732 cy**, P99 **28,116 cy**, max **35,599 cy**, and **0 regressions** vs V66; **136 misses** on the 48-scene staggered world (down from 495 in V66); **7/7** solo sequences matching the original reference (`ready_after_start=160`).
- **Wave 2B (latest measured experimental prototype, not a frozen stable V68 release)**: **89 misses** (-98.0% vs V41's 4,426; -91.1% vs V66's 999; -48.6% vs Wave 1D's 173), with **175/192** scenes at 0 misses across 48,248 logical updates, max streak **11**, mean **15,158.56 cy** (-4,527.74 cy vs V66, -2,419.64 cy vs Wave 1D), median **14,370 cy**, P95 **22,412 cy**, P99 **26,455 cy**, max **40,319 cy**, and 0 trajectory/load divergences. On the 48-scene staggered world, misses drop to **28** (-94.3% vs 495 in V66), with **43/48** scenes at 0 misses, 0 regressions vs V66, and 48/48 world-state identical.

[Timing data](docs/frame-timing.csv) · [Streak data](docs/frame-streak.csv)

## Original input and historical updates

The V67 cumulative patch targets the 40,976-byte Super Mario Bros. (World) image with its specific 16-byte NES 2.0 header. The original SHA-256 is `0b3d9e1f01ed1668205bab34d6c82b0e281456e137352e4f36a9b2cfa3b66dea`. The cumulative patch remains local while permissions for the supplied base patch are unresolved. The historical V65 incremental update uses V63 as its base. [Historical V65 update and instructions](https://github.com/pomercier/mario-4p-nes/releases/tag/v65)

## Known limitations

**Wave 2B is an experimental prototype, not a frozen stable V68 release**: it still exhibits **8 local regressions** relative to Wave 1D (3 relative to V66), mostly in **7-4** (46/89 remaining misses, driven by Pair-B platform fallbacks) plus **5-1 super**, **8-2**, **6-2 fire**, and **1-2 super**. Active **Wave 2C** work targets eliminating platform, low-ceiling, and false-victory fallbacks, fixing boot WRAM copy timing, and removing remaining `SwapPairs` overhead. Hardware 8-sprite scanline contention can still cause flicker, unverified simultaneous audio edge combinations remain open, and **real physical NTSC NES hardware validation remains pending** (all current checks are emulator-verified in FCEUX). [Hardware and roadmap](HARDWARE.md)

## Build status

**V66** is the latest frozen local release (with **V67** as the latest versioned checkpoint), **Wave 1D** (`5ce02035c1aa6ebb0228bc02d07d307a99bf8bc42069f442cd5bb1b37fb29a65`) is the latest clean main-benchmark reference, and **Wave 2B** (`4722af7cc5c51067f72d26ab4ad6b2a8e40163c1c76ab9fb26949f0e8bac0565`) is the latest measured experimental prototype while **Wave 2C** is in progress. All builds and patches stay local while the supplied base patch’s redistribution terms are reviewed; the public V65 incremental update remains available from V63. [Rights and acknowledgements](LEGAL.md)
