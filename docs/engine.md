# Engine & validation

## Four controllers, one world

Each controller drives its own character. Movement, collision rectangles, fireballs, score, and lives belong to individual players. The camera, enemies, platforms, and level transitions are shared. The engine reuses the original gameplay routines for common world events and uses player-specific storage for concurrent actions.

The renderer selects character art through the mapper and schedules sprites within the NES scanline limit. Tests run at native NTSC speed with frameskip and overclocking disabled.

## What playtesting covers

- Solo replays against the unmodified game compare movement, transitions, and audio.
- Recorded four-controller sequences replay from cold boot and verify that all selected players appear at level transitions.
- Targeted fixtures check projectiles, pickups, moving platforms, and simultaneous inputs. Timed scenarios compare the resulting player and world states.

Current checks focus on how linked balance lifts respond when players occupy opposite platforms and on frame timing in crowded four-player scenes. Verification on the original console remains pending.

[Hardware & controls](../HARDWARE.md) · [Back to Mario 4P](../README.md)
