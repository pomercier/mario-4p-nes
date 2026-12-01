# Mario 4P · NES

![Mario 4P arcade artwork with a cartridge and four color-coded controllers](docs/media/arcade.png)

[Engine notes](docs/engine.md) · [Hardware and roadmap](HARDWARE.md) · [Changelog](CHANGELOG.md) · [Contributing](CONTRIBUTING.md) · [Rights](LEGAL.md)

Four people play together as Mario, Luigi, Toad, and Peach, each with small, super, and fire forms. The original Super Mario Bros. sets the standard for physics, interactions, graphics, sound, and pacing. The project targets a stock NES with Four Score and preserves the objects, projectiles, and collisions.

## Current checkpoint

| | |
| --- | --- |
| Reference build | **V64** |
| First public release | [V63 xdelta release](https://github.com/pomercier/mario-4p-nes/releases/tag/v63) · Requires the exact local V62 build |
| SHA-256 | `5d9d0d6f37b81cda96e2013a936eeb0d0e12e84457cae7adf1e69cc58cfd76ff` |
| Players | P1 Mario · P2 Luigi · P3 Toad · P4 Peach |
| Hardware target | NTSC NES · Four Score · VRC6b / mapper 26 · 64 KiB PRG · 256 KiB CHR |
| Estimated project completion | **88%** |
| Next | Reduce sustained overruns in 5-4, 7-2, and 8-1 |

## Gameplay and hardware

Mario, Luigi, Toad, and Peach each read their own controller and have their own score, life count, forms, and fireballs. Two player pairs share the level, enemy and platform interactions, and transitions. The V64 controller-only replay clears 1-1 through 2-1 in four-player mode and enters 2-2. Physical confirmation on a stock NTSC NES, Four Score, and a compatible cartridge is pending. Tests use the stock clock and the PPU's eight-sprites-per-scanline limit. [Hardware checklist](HARDWARE.md)

## Inside the engine

![Four Score input feeds the CPU, player contexts and world collisions. Actor results feed graphics and frame output.](docs/media/engine.png)

Resident collision rectangles keep player identities stable across pair swaps. Each pass reuses the original collision and movement routines where possible. The graphics path selects CHR banks and prepares OAM for the PPU. Award and hazard events feed the APU queues.

![Animated diagram of each owner’s two fireball slots and the four stages of a projectile update.](docs/media/projectile-flow.gif)

Both pairs share a fixed-gravity movement core. Toad and Peach update their projectiles directly in cartridge RAM and call the shared native enemy reaction on contact.

## Development timeline

![Six arcade-style checkpoints showing the engine's evolution from V12 through V64](docs/media/timeline.png)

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

## Frame timing

![Missed updates in 192 matched NTSC scenarios, from 4,426 in V41 to 1,076 in V64. The longest streak falls from 186 in V48 to 43 in V64.](docs/media/cadence.png)

V64 misses **1,076 updates**, down **5.8%** from V63 and **75.7%** from V41. All 192 scenes reproduce actor trajectories and workload. Thirty-one improve, and 146 meet every deadline. Three separate 48-scene runs also reproduce enemy and projectile traces. Their misses fall from **564 to 534**, **76 to 72**, and **326 to 313**. The longest streak is **43** in 5-4. The streaks in 7-2 and 8-1 are **41** and **34**. [Timing data](docs/frame-timing.csv) · [Streak data](docs/frame-streak.csv)

## Known limitations

Crowded water and castle scenes can still exceed the frame budget. Hardware sprite contention can still cause flicker. Seven solo replays match the original across the measured fields, including the attract camera. The simultaneous 1-Up and death cue has been verified in emulation. Other audio combinations remain open. [Hardware and roadmap](HARDWARE.md)

## Build status

The published checkpoint can be identified by version and SHA-256. The development build uses lawfully obtained local inputs and a 6502 assembler. The engine, its fixtures, and the build instructions for those inputs are pending a review of the required patch. [Rights and acknowledgements](LEGAL.md)
