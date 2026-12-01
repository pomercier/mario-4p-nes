# Hardware and roadmap

V67 targets an NTSC NES, Four Score, and mapper 26 (VRC6b), with 64 KiB PRG and 256 KiB CHR. The current results come from NTSC emulation with the stock clock and hardware sprite limit enabled. The 192 cases cover 32 levels, three forms and two input patterns. They measure matched workloads. The separate four-controller replay clears 1-1 through 2-1 and reaches 2-2.

1. Reduce the highest remaining streaks. The main set reaches 29 consecutive misses in 5-4. Staggered inputs in 8-1 reach 67. Profile player rendering, enemy collision work, terrain classification, and pair-state exchange on those frames. The next targets are 850 total misses, then 719. The affected-scene and streak targets are 25 and 10, with matching trajectories and workloads.
2. Cover concurrent pickups, audio queues and area transitions across both actor pairs. Continue the natural controller replay from 2-2.
3. Compare cold boot, scrolling, sprite contention, Four Score inputs and audio on a stock NTSC console with a compatible mapper-26 cartridge. Run 2-2 and 7-2 with four shooting players. Try 4-1 with Lakitu and Spiny and 5-4 with firebars. Check the four coin counters and the life awarded on the hundredth coin. Listen for a 1-Up while a different actor falls.

[Timing data](docs/frame-timing.csv)
