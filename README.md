# Mario 4P · NES

![Mario 4P arcade artwork with a cartridge and four color-coded controllers](docs/media/arcade.png)

[Engine notes](docs/engine.md) · [Hardware and roadmap](HARDWARE.md) · [Changelog](CHANGELOG.md) · [Contributing](CONTRIBUTING.md) · [Rights](LEGAL.md)

Four people play together as Mario, Luigi, Toad, and Peach, each with small, super, and fire forms. The original Super Mario Bros. sets the standard for physics, interactions, graphics, sound, and pacing. The project targets a stock NES with Four Score and preserves the objects, projectiles, and collisions.

## Current checkpoint

| | |
| --- | --- |
| Reference build | **V50** |
| SHA-256 | `959ea65314f1721c1db43c044df775e74a35aa98fb41faf73f7969ef9cdd9a82` |
| Players | P1 Mario · P2 Luigi · P3 Toad · P4 Peach |
| Hardware target | NTSC NES · Four Score · VRC6b / mapper 26 · 64 KiB PRG · 256 KiB CHR |
| Estimated project completion | **75%** |
| Next | Reduce the remaining long stalls in water and crowded scenes |

## Gameplay and hardware

Mario, Luigi, Toad, and Peach each read their own controller and have their own score, life count, forms, and fireballs. Two player pairs share the level, enemy and platform interactions, and transitions. The V50 controller-only replay clears 1-1 through 2-1 in four-player mode and enters 2-2. Physical confirmation on a stock NTSC NES, Four Score, and a compatible cartridge is pending. Tests use the stock clock and the PPU's eight-sprites-per-scanline limit. [Hardware checklist](HARDWARE.md)

## Inside the engine

![Four Score input feeds the CPU, player contexts and world collisions. Actor results feed graphics and frame output.](docs/media/engine.png)

Resident collision rectangles keep player identities stable across pair swaps. Each pass reuses the original collision and movement routines where possible. The graphics path selects CHR banks and prepares OAM for the PPU. Award and hazard events feed the APU queues.

## Development timeline

![Six arcade-style checkpoints showing the engine's evolution from V12 through V50](docs/media/timeline.png)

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

## Frame timing

![Missed updates in 192 matched NTSC scenarios, from 4,426 in V41 to 3,389 in V50.](docs/media/cadence.png)

V50 misses **3,389 updates**, down **12.5%** from V49 and **22.2%** from V48. The longest streak falls from 185 to 168 consecutive misses. Sixteen scenes improve and all 192 match their reference trajectories and measured workloads. The workload combines 32 levels, three forms and two input patterns. [Chart data](docs/frame-timing.csv)

## Known limitations

Crowded water and castle scenes can still exceed the frame budget. Hardware sprite contention can still cause flicker. The solo title demo has six one-pixel camera differences in the long replay, and audio cue ordering during simultaneous rewards and a death needs dedicated validation. [Hardware and roadmap](HARDWARE.md)

## Build status

The published checkpoint can be identified by version and SHA-256. The development build uses lawfully obtained local inputs and a 6502 assembler. The engine, its fixtures, and the build instructions for those inputs are pending a review of the required patch. [Rights and acknowledgements](LEGAL.md)
