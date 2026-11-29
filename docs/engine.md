# Engine notes

## Player ownership

Four Score serial input feeds four logical controllers. Two pairs run through the shared world in a fixed order. A player's form, life and score belong to the controller that earned them. Persistent collision rectangles stay in player-owned storage. Pair switching adapts the remaining state to routines shared by the four characters.

## Frame budget

The CPU receives an interrupt at vertical blank. The game prepares scroll and sprite data in time for the display and interleaves the simulation with input and sound service. A missed update is a frame where the previous engine update is still working. Sprite contention is a separate issue: a stock PPU can show only eight sprite records per scanline. The hardware tests keep that limit enabled.

## Comparing builds

The performance benchmark enters each of the 32 levels in three forms and runs two controller patterns per form. Compare total misses and the longest run of consecutive misses only when actor trajectories, duration and measured enemy and projectile workload match. Short, controlled scenarios test interactions such as an award pending during death, while full controller replays cover transitions under normal input.

## Physical verification

The 192-scene comparison uses NTSC emulation. Record cold boot, reset and Four Score inputs on a stock console, and check the exact build fingerprint before reporting hardware behavior. [Hardware checklist](../HARDWARE.md)
