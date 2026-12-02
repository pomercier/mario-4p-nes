# Hardware and roadmap

The project targets a stock NTSC NES, Four Score and VRC6b (mapper 26), with 64 KiB PRG and 256 KiB CHR. Benchmarks use the stock clock, zero frameskip and the eight-sprites-per-scanline limit in FCEUX. Physical validation remains open.

| Matched NTSC suite | Scenes | V66 missed updates | V69 missed updates |
| --- | ---: | ---: | ---: |
| Main | 192 | 999 | 0 |
| World | 48 | 495 | 0 |
| Holdout | 48 | 299 | 0 |
| Unseen | 48 | 63 | 0 |

The additional 48-scene reserved suite also records zero misses. A one-call diagnostic correction to V66 restores physical ownership of the edge collision box used in the 2-1 comparison. The corrected witness matches the candidate at update 282. The seven solo replays match all 16 measured fields. The highest sampled V69 frame takes 29,670 CPU cycles against a nominal 29,780-cycle frame budget, an increase of 34 cycles in nominal headroom from V68. Physical timing headroom remains unmeasured.

A cold-boot replay of four controller masks per hardware frame clears the first ten stages and reaches 3-3 after 28,747 hardware frames. All four players retain their starting lives. V69 matches the V68 transition ledger and 177,885 frame-level APU writes in FCEUX. Mednafen 1.32.1 recognizes mapper 26 and renders the V68 title. Four-controller gameplay on Mednafen remains open.

1. Extend coverage beyond the five timing suites. Validate additional interactions and continue the traversal from 3-3.
2. Inventory physical player state and remaining context swaps. Consolidate resident paths while preserving event order and the measured frame pacing.
3. Validate interactions and extend four-controller traversal across the 32 levels. Check individual awards, concurrent audio, transitions and elimination paths.
4. Test cold boot, reset, scrolling, Four Score input, eight-sprite scanline contention and audio on a stock console. Check 2-2 and 7-2 with four shooting players, 4-1 with Lakitu and Spiny, and 5-4 with firebars. Verify the four coin counters, 100-coin extra lives and concurrent extra-life/death cues.

[Timing data](docs/frame-timing.csv) · [Streak data](docs/frame-streak.csv)
