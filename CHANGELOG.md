# Changelog

## V55

- Keep coin digits and the Four Score pause edges in physical player storage.
- Continue batching empty enemy slots after the first native update. Stream consecutive custom sprite tiles through their rows.
- Record 2,053 missed updates. The repeated V54 run records 2,324 when both builds finish each final update.

## V54

- Keep enemy box scans in the resident projectile bank and call the native reaction on contact.
- Reduce the repeated player checks for each firebar point.
- Record 2,323 missed updates and a longest streak of 55 across the 192-scene comparison.

## V53

- Update Toad and Peach’s fireballs directly in cartridge RAM.
- Use exact lookup tables for the underwater bubble masks.
- Record 2,426 missed updates in the same comparison.

## V52

- Connect bubble geometry directly to the sprite stage and shorten the shared frame path.
- Record 3,245 missed updates and improve 31 of 192 scenes against V50.

## V51

- Make the common underwater and projectile paths cheaper.
- Restore the solo title-demo camera and the extra-life cue for an award recovered during a death.
- Record 3,305 missed updates in the same benchmark.

## V50

- Group an expensive player pose into one banked draw and reuse shared underwater checks.
- Record 3,389 missed updates in 192 matched scenarios, down from 3,873 in V49.
- Replay five consecutive levels with all four players and confirm the 2-2 exit in a separate three- and four-player fixture.

## V49

- Keep each player's collision rectangle resident across pair switches.
- Settle earned points and extra lives before an overlapping death reloads the area.

## V47–V48

- Route underwater bubble work through a single bank change per pass.
- Correct the intermission HUD and restore the original solo Game Over task.

## Earlier checkpoints

See the illustrated [timeline](README.md#development-timeline) for the path from the original four-player prototypes to the measured releases.
