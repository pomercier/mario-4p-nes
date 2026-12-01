# Mario 4P · NES

![Mario 4P arcade artwork with a cartridge and four color-coded controllers](docs/media/arcade.png)

[Engine notes](docs/engine.md) · [Hardware and roadmap](HARDWARE.md) · [Changelog](CHANGELOG.md) · [Contributing](CONTRIBUTING.md) · [Rights](LEGAL.md)

Four people play together as Mario, Luigi, Toad, and Peach, each with small, super, and fire forms. The original Super Mario Bros. sets the standard for physics, interactions, graphics, sound, and pacing. The project targets a stock NES with Four Score and preserves the objects, projectiles, and collisions.

## Current checkpoint

| | |
| --- | --- |
| Reference build | **V67** |
| Historical incremental update | [V65 xdelta release](https://github.com/pomercier/mario-4p-nes/releases/tag/v65) · Requires the exact local V63 build |
| SHA-256 | `92e05c0bbed88a46fbc9718373b8d08d75c218d8b269951eab308eecf33f7c49` |
| Players | P1 Mario · P2 Luigi · P3 Toad · P4 Peach |
| Hardware target | NTSC NES · Four Score · VRC6b / mapper 26 · 64 KiB PRG · 256 KiB CHR |
| Estimated project completion | **89%** |
| Next | Accelerate player rendering, enemy contact checks, and reduce pair-context switching |

## Gameplay and hardware

Mario, Luigi, Toad, and Peach each read their own controller and have their own score, life count, forms, and fireballs. Two player pairs share the level, enemy and platform interactions, and transitions. The V67 controller-only replay clears 1-1 through 2-1 in four-player mode and enters 2-2. Physical confirmation on a stock NTSC NES, Four Score, and a compatible cartridge is pending. Tests use the stock clock and the PPU's eight-sprites-per-scanline limit. [Hardware checklist](HARDWARE.md)

## Inside the engine

![Four Score input feeds the CPU, player contexts and world collisions. Actor results feed graphics and frame output.](docs/media/engine.png)

Resident collision rectangles keep player identities stable across pair swaps. Each pass reuses the original collision and movement routines where possible. The graphics path selects CHR banks and prepares OAM for the PPU. Award and hazard events feed the APU queues.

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

## Frame timing

![Missed updates in 192 matched NTSC scenarios, from 4,426 in V41 to 949 in V67. The longest streak falls from 186 in V48 to 29 in V67.](docs/media/cadence.png)

V67 misses **949 updates**, down **5.0%** from V66 and **78.6%** from V41. All 192 scenes reproduce actor trajectories and workloads. Twenty improve, zero regress, and 147 meet every deadline. Three separate 48-scene runs also reproduce enemy and projectile traces. Their misses fall from **495 to 469**, **63 to 56**, and **299 to 286**. The streak in 8-1 falls from **23 to 19**, and 5-4 falls from **31 to 29**. The maximum is **29** in the main set and **67** in the staggered-input sets. [Timing data](docs/frame-timing.csv) · [Streak data](docs/frame-streak.csv)

## Original input and historical updates

The V67 cumulative patch targets the 40,976-byte Super Mario Bros. (World) image with its specific 16-byte NES 2.0 header. The original SHA-256 is `0b3d9e1f01ed1668205bab34d6c82b0e281456e137352e4f36a9b2cfa3b66dea`. The cumulative patch remains local while permissions for the supplied base patch are unresolved. The historical V65 incremental update uses V63 as its base. [Historical V65 update and instructions](https://github.com/pomercier/mario-4p-nes/releases/tag/v65)

## Known limitations

Crowded water and castle scenes can still exceed the frame budget. Hardware sprite contention can still cause flicker. Seven solo replays match the original across the measured fields, including the attract camera. The simultaneous 1-Up and death cue has been verified in emulation. Other audio combinations remain open. [Hardware and roadmap](HARDWARE.md)

## Build status

V67 is the locally verified checkpoint. Its fingerprint appears above. The development checkout builds it with `python tools/build_rom.py --v67` using local inputs and a 6502 assembler. The public V65 update remains available from V63. The cumulative V67 patch stays local while the supplied patch’s redistribution terms are reviewed. [Rights and acknowledgements](LEGAL.md)
