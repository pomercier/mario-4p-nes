# Engine & validation

The selector binds physical controllers to unique character identities before starting the native engine. Scores, coins, lives, poses and projectiles belong to those identities; the camera, world, enemies and platforms remain shared. The new HUD filters unselected characters, and the timer and bonus use the active party.

See [architecture and source responsibilities](../ARCHITECTURE.md) and the [hardware and automated validation record](HARDWARE_VALIDATION.md). Timing tests preserve the stock NTSC clock and sprite limit.

[Hardware & controls](../HARDWARE.md) · [Back to Mario 4P](../README.md)

In v1.1.1, PRG bank 9 coordinates shared vine initialization and room transitions. Native Spiny tiles are carried directly from the original CHR; the level-specific OAM direction adapter uses the existing allocator without changing enemy simulation.
