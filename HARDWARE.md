# Hardware and roadmap

V52 targets an NTSC NES, Four Score, and mapper 26 (VRC6b), with 64 KiB PRG and 256 KiB CHR. The current results come from NTSC emulation with the stock clock and hardware sprite limit enabled. The 192 cases cover 32 levels, three forms and two input patterns. They measure matched workloads. The separate four-controller replay clears five consecutive levels.

1. Reduce the longest missed-update streak, currently 166 updates in 7-2. The next aggregate target is 2,800 missed updates with matching actor trajectories and workloads.
2. Cover concurrent pickups, audio queues and area transitions across both actor pairs. Continue the natural controller replay from 2-2.
3. Compare cold boot, scrolling, sprite contention, Four Score inputs and audio on a stock NTSC console with a compatible mapper-26 cartridge. Run 2-2 and 7-2 with four shooting players, and listen for a 1-Up while a different actor falls.

[Timing data](docs/frame-timing.csv)
