# Engine & validation

The selector binds physical controllers to unique character identities before starting the native engine. Scores, coins, lives, poses and projectiles belong to those identities; the camera, world, enemies and platforms remain shared. The new HUD filters unselected characters, and the timer and bonus use the active party.

See [architecture and source responsibilities](../ARCHITECTURE.md) and the [hardware and automated validation record](HARDWARE_VALIDATION.md). Timing tests preserve the stock NTSC clock and sprite limit.

[Hardware & controls](../HARDWARE.md) · [Back to Mario 4P](../README.md)

In v1.1.1, PRG bank 9 coordinates shared vine initialization and room transitions. Native Spiny tiles are carried directly from the original CHR; the level-specific OAM direction adapter uses the existing allocator without changing enemy simulation.

In v1.1.2, the resident status dispatcher prebinds physical controller destinations while keeping native identity-based accounting. Cold Bank 9 adapters render ordered headers and life counters. Two dedicated CHR portrait banks, a neutral palette gate, and a flagpole-only pose selector avoid changing simulation.

In v1.1.3, the flagpole adapter selects a dedicated presentation marker on the native scripted descent, then restores the original climb OAM geometry before drawing. Twelve original grip frames (two phases per character/form) occupy previously unused logical pose IDs. The four collision-safe physical layouts remain available per character, with CHR portrait banks $FE/$FF reserved. Unreachable Fire-small motion variants share the neutral small art; the native scripted morph and death art are retained. The normal pose-binding path retains its instruction timing.
