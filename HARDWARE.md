# Hardware and roadmap

The project targets a stock NTSC NES, Four Score and VRC6b (mapper 26), with 64 KiB PRG and 256 KiB CHR. Benchmarks use the stock clock, zero frameskip and the eight-sprites-per-scanline limit in FCEUX. Physical validation remains open.

| Matched NTSC suite | Scenes | V66 missed updates | Wave 4D missed updates |
| --- | ---: | ---: | ---: |
| Main | 192 | 999 | 0 |
| World | 48 | 495 | 0 |
| Holdout | 48 | 299 | 0 |
| Unseen | 48 | 63 | 0 |

The additional reserved suite recorded zero misses with 47 of 48 valid comparisons. A 2-1 run ends eight updates early when Peach dies. Across the seven solo replays, all 16 measured fields match the original.

1. Resolve the 2-1 divergence and extend detailed world-state comparison to the main benchmark. Repeat all five suites on the exact reproducible candidate.
2. Inventory physical player state and remaining context swaps. Consolidate resident paths while preserving event order and the measured frame pacing.
3. Validate interactions and extend four-controller traversal across the 32 levels. Check individual awards, concurrent audio, transitions and elimination paths.
4. Test cold boot, reset, scrolling, Four Score input, eight-sprite scanline contention and audio on a stock console. Check 2-2 and 7-2 with four shooting players, 4-1 with Lakitu and Spiny, and 5-4 with firebars. Verify the four coin counters, 100-coin extra lives and concurrent extra-life/death cues.

[Timing data](docs/frame-timing.csv) · [Streak data](docs/frame-streak.csv)
