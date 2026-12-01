# Mario 4P · NES

![Mario 4P arcade artwork with a cartridge and four color-coded controllers](docs/media/arcade.png)

[Engine notes](docs/engine.md) · [Hardware and roadmap](HARDWARE.md) · [Changelog](CHANGELOG.md) · [Contributing](CONTRIBUTING.md) · [Rights](LEGAL.md)

Four people play together as Mario, Luigi, Toad, and Peach, each with small, super, and fire forms. The original Super Mario Bros. sets the standard for physics, interactions, graphics, sound, and pacing. The project targets a stock NES with Four Score and preserves the objects, projectiles, and collisions.

## Current checkpoint

| | |
| --- | --- |
| Reference build | **V65** |
| Latest public update | [V65 xdelta release](https://github.com/pomercier/mario-4p-nes/releases/tag/v65) · Requires the exact local V63 build |
| SHA-256 | `396e859a35e5e420529ed54f3e7fb8c3dcd18f248656d3aaaf0f5415d7e7a910` |
| Players | P1 Mario · P2 Luigi · P3 Toad · P4 Peach |
| Hardware target | NTSC NES · Four Score · VRC6b / mapper 26 · 64 KiB PRG · 256 KiB CHR |
| Estimated project completion | **89%** |
| Next | Reduce sustained overruns in 5-4, 7-2, and 8-1 |

## Gameplay and hardware

Mario, Luigi, Toad, and Peach each read their own controller and have their own score, life count, forms, and fireballs. Two player pairs share the level, enemy and platform interactions, and transitions. The V65 controller-only replay clears 1-1 through 2-1 in four-player mode and enters 2-2. Physical confirmation on a stock NTSC NES, Four Score, and a compatible cartridge is pending. Tests use the stock clock and the PPU's eight-sprites-per-scanline limit. [Hardware checklist](HARDWARE.md)

## Inside the engine

![Four Score input feeds the CPU, player contexts and world collisions. Actor results feed graphics and frame output.](docs/media/engine.png)

Resident collision rectangles keep player identities stable across pair swaps. Each pass reuses the original collision and movement routines where possible. The graphics path selects CHR banks and prepares OAM for the PPU. Award and hazard events feed the APU queues.

![Animated diagram of each owner’s two fireball slots and the four stages of a projectile update.](docs/media/projectile-flow.gif)

Both pairs share a fixed-gravity movement core. Toad and Peach update their projectiles directly in cartridge RAM and call the shared native enemy reaction on contact.

## Development timeline

![Six arcade-style checkpoints showing the engine's evolution from V12 through V65](docs/media/timeline.png)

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

## Frame timing

![Missed updates in 192 matched NTSC scenarios, from 4,426 in V41 to 1,034 in V65. The longest streak falls from 186 in V48 to 41 in V65.](docs/media/cadence.png)

V65 misses **1,034 updates**, down **3.9%** from V64 and **76.6%** from V41. All 192 scenes reproduce actor trajectories and workload. Twenty improve, and 147 meet every deadline. Three separate 48-scene runs also reproduce enemy and projectile traces. Their misses fall from **534 to 515**, **72 to 65**, and **313 to 303**. The streak in 5-4 falls from **43 to 31**. The longest remaining streak is **41** in 7-2. [Timing data](docs/frame-timing.csv) · [Streak data](docs/frame-streak.csv)

## Apply the public update

Apply the V65 patch to the exact V63 build and compare the SHA-256 values in the release. The release lists commands for Windows, Linux, and macOS. The original local build input is the 40,976-byte Super Mario Bros. (World) cartridge payload with its specific 16-byte NES 2.0 header. Its SHA-256 is `0b3d9e1f01ed1668205bab34d6c82b0e281456e137352e4f36a9b2cfa3b66dea`. The cumulative patch remains local while permissions for the supplied base patch are unresolved. [Download and instructions](https://github.com/pomercier/mario-4p-nes/releases/tag/v65)

## Known limitations

Crowded water and castle scenes can still exceed the frame budget. Hardware sprite contention can still cause flicker. Seven solo replays match the original across the measured fields, including the attract camera. The simultaneous 1-Up and death cue has been verified in emulation. Other audio combinations remain open. [Hardware and roadmap](HARDWARE.md)

## Build status

The published checkpoint can be identified by version and SHA-256. The development build uses lawfully obtained local inputs and a 6502 assembler. The engine, its fixtures, and the build instructions for those inputs are pending a review of the required patch. [Rights and acknowledgements](LEGAL.md)
