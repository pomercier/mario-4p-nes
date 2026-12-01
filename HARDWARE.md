# Hardware and roadmap

The project targets an NTSC NES, Four Score, and mapper 26 (VRC6b), with 64 KiB PRG and 256 KiB CHR, using the stock clock, no overclock, no frameskip, and the hardware eight-sprites-per-scanline limit enabled. All current timing results come from stock-clock NTSC emulation in FCEUX across 192 matched workload scenarios (32 levels, three forms, two input patterns) and a 48-scene staggered world suite. The V66 frozen local release records 999 misses (V67 checkpoint: 949 misses), the **Wave 1D** clean benchmark reference records **173 misses** (0 regressions vs V66, max streak 9, 7/7 solo parity), and the **Wave 2B** experimental WRAM-resident Pair-B prototype reaches **89 misses** on 192 scenes (max streak 11) and **28 misses** on the 48-scene staggered suite.

1. **Wave 2C (in progress)**: Eliminate the 8 local regressions seen in the experimental Wave 2B prototype vs Wave 1D—especially Pair-B platform fallbacks in 7-4 (46/89 remaining misses) plus 5-1 super, 8-2, 6-2 fire, and 1-2 super—along with low-ceiling/false-victory fallbacks and boot WRAM copy timing, moving toward zero `SwapPairs` and zero missed updates.
2. Cover concurrent pickups, audio queues, and area transitions across both actor pairs, and continue the natural four-controller replay beyond 2-2.
3. **Real physical NES hardware validation (open / pending)**: Compare cold boot, scrolling, sprite contention, Four Score inputs, and audio on a stock NTSC console with a compatible mapper-26 cartridge. Run 2-2 and 7-2 with four shooting players, 4-1 with Lakitu and Spiny, and 5-4 with firebars; verify the four coin counters, 100-coin 1-Up awards, and concurrent 1-Up/death cues.

[Timing data](docs/frame-timing.csv) · [Streak data](docs/frame-streak.csv)
