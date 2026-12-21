# v1.2.3 validation record — 2026-12-21

Cloud bonus areas (World 2-1, 3-1, 5-2, and 6-2) now activate the right-moving cloud lift (`$2A`) when any character—including Toad or Peach—lands on it (`src/platform_contacts.asm`), and preserve native cloud bonus exits (`$0743 != 0`, `$0759 == 0`) instead of treating bottom-of-screen exits as multiplayer pit deaths (`src/local_respawn.asm`, `src/warp_room.asm`). Horizontal scrolling stays unlocked while teammates remain on screen, and all living actors across both identity pairs coordinate a clean fall-from-sky return (`$03`) to the parent level.

Output SHA-256: `c7f246a47c085cde0a884fa926c2f4046c50b6d561da8137a2db73faa8c815b6`.

| Automated checks | Result |
| --- | --- |
| World 2-1 cloud bonus (all 15 character combinations + reversed orders) | 17 / 17 passed (`plat_dx=59` over 60 frames matching `smb.nes`, zero deaths, clean return) |
| Other cloud bonus zones (Worlds 3-1, 5-2, 6-2 across 1P/2P/4P) | 12 / 12 passed (`$2B` and `$34` cloud levels) |
| Ordinary non-cloud pit death regression | Passed (individual multiplayer death intact in World 2-1 main area) |
| Warp-vine regression (`tests/warp_spiny.lua`) | 64 / 64 passed |
| Starman & Fire Flower animation (`tests/star_flower_animation.lua`) | 20 / 20 passed |
| Native death audio (`tests/local_death_audio.lua`) | Passed (180-frame native event `$01`, area music resumed) |
| Unit tests & reproducibility | 9 / 9 Python unit tests passed; two independent builds match byte for byte |
| Distribution | Source-only build, Xdelta decode, local IPS round trip and browser manifest verified |

Reproduction:

```sh
python3 build.py original.nes --both --output-dir build
python3 tools/audit_runtime.py --rom build/Mario_4P.nes --script tests/cloud_bonus_areas.lua
python3 tools/create_ips.py original.nes build/Mario_4P.nes build/Mario_4P.ips
```

Hardware retest of v1.2.3 is pending. Previous release validation is retained below.

## v1.2.2 validation record — 2026-12-21

Toad and Peach's sprite attribute bytes (`$018C`/`$018D`) now retain palette 2 in normal play, room entry, individual respawn, and non-star partner draws while allowing `$AD70` (Starman) and `Cold_State0C` (Fire Flower) to cycle palettes 0–3 directly. Removing the unconditional `AND #$FC; ORA #$02` mask from `DrawPlayerB_AttrBank` saves 8 CPU cycles per normal frame, and a Bank-1 ROM helper (`$C478`) guards the fallback renderer from cold boot onward.

Output SHA-256: `a074cb35744fbe8566b3d2aeb986516510989563572701cd32cd484f23ca4c5c`.

| Automated checks | Result |
| --- | --- |
| All `(star_player, flower_player)` permutations | 16 / 16 passed across Mario, Luigi, Toad and Peach (pre, during `$DF`, post, and Star expiry) |
| Star player forms (Small, Super, Fire) | 4 / 4 additional Toad/Peach form checks passed (20 total cases in `tests/star_flower_animation.lua`) |
| Non-star teammate palettes | Verified Mario=0, Luigi=1, Toad=2, Peach=2 before, during, and after every Star/Flower event |
| Native death audio regression | 180-frame native event `$01` verified, zero pipe requests, area music resumed |
| Unit tests & reproducibility | 9 / 9 Python unit tests passed; two independent builds match byte for byte |
| Distribution | Source-only build, Xdelta decode, local IPS round trip and browser decoder verified |

Reproduction:

```sh
python3 build.py original.nes --both --output-dir build
python3 tools/audit_runtime.py --rom build/Mario_4P.nes --script tests/star_flower_animation.lua
python3 tools/create_ips.py original.nes build/Mario_4P.nes build/Mario_4P.ips
```

Hardware retest of v1.2.2 is pending. Previous release validation is retained below.

## v1.2.1 validation record — 2026-12-15

Individual deaths previously requested square-channel effect $10 (pipe entry). They now select the native event music $01. The original sound engine, music data and single-player sequence are unchanged. The cold respawn service retains the current area cue and requests it on the next available HUD service tick after the native melody finishes. Multiple overlapping fatalities share the same melody; incoming area, collective death and game-over cues retain priority.

Output SHA-256: `e5113e0f1db1203f2310bc4fc04ca38e763890bebec7b3e9b5baee73018a196b`.

| Automated checks | Result |
| --- | --- |
| Original native death melody | 180 NTSC frames; 56 APU note writes exactly match the original ROM |
| Character identities / area music | Mario, Luigi, Toad and Peach; native overworld, underground, water and castle cues restored |
| Overlapping deaths | One complete shared melody, no unwanted restart or pipe request |
| Death/respawn matrix | 64/64 old PPU, 64/64 new PPU, 16/16 standard-controller assignments; 2,448 scenarios |
| Pause, checkpoint, timeout, immunity and transition edge cases | 27 passed |
| Actual warp transitions while waiting | 3 passed |
| Solo | Four frame traces and original Mario replay identical to v1.2.0 |
| Actor and world traces | All ten suites byte-identical to v1.2.0 |
| NTSC timing | 810 scenarios, 233,834 frames, zero missed updates; peak 29,778 CPU cycles |
| Distribution | Source-only build, Xdelta decode, local IPS round trip and browser decoder agree |

Reproduction:

```sh
python3 build.py original.nes --both --output-dir build
ORIGINAL_SOUND_REFERENCE=1 python3 tools/audit_runtime.py --rom original.nes --script tests/local_death_audio.lua --players 1
AUDIO_PARTY=4321 AUDIO_STAGE=1-4 python3 tools/audit_runtime.py --rom build/Mario_4P.nes --script tests/local_death_audio.lua
AUDIO_PARTY=4321 AUDIO_OVERLAP=1 python3 tools/audit_runtime.py --rom build/Mario_4P.nes --script tests/local_death_audio.lua
```

The sound test records actual note-register writes in FCEUX, not just the requested event index. Hardware retest of the new version is pending. Previous release validation is retained below.

## v1.2.0 validation record — 2026-12-14

The new multiplayer death path preserves the other actors' simulation, controller routing, scores and coins. The committed identity mask distinguishes single-player selection from the engine's highest-identity mode. A waiting actor uses the native inactive-life flag, with its remaining life count in the low bits and a distinct permanent-elimination value. The bounded spawn search checks current collision tiles, viewport limits and active actors/enemies. The normal periodic HUD service also services pending respawns. The native hurt timer supplies immunity; no new timer rate or sprite-limit override is used.

Output SHA-256: `ddbd4d30bafe6b86cbaaf355ac85fdf8ae8c20684f34e4a35c42cf0bd15c70a4`.

| Automated checks | Result |
| --- | ---: |
| Ordered 1–4 player assignments, old PPU | 64 / 64; 1,144 scenarios |
| Ordered 1–4 player assignments, new PPU | 64 / 64; 1,144 scenarios |
| Standard controllers without Four Score | 16 / 16; 160 scenarios |
| Pit deaths, Small/Super/Fire | 1,224 actor/form cases across all input configurations |
| Lethal enemy contacts, final elimination, simultaneous/staggered deaths | Covered in every multiplayer assignment |
| Focused special cases (2, 3 and 4 players) | 27 passed: upstream placement, last waiting actor, pause and contact immunity, unsafe checkpoint fallback, collective timeout, underwater and castle respawn, elimination and waiting across native level loading |
| Native firebar lethal and shrink contacts | 18 passed, including solo Toad and Peach |
| Selector, HUD, pause and power-up/score/coin/death fixtures | 64 assignments, 196 active-controller checks, 768 native countdown awards |
| Solo death traces | All four identities match v1.1.4 frame-for-frame; original Mario replay remains identical |
| Stock NTSC timing | 810 scenarios, 233,834 sampled frames, zero missed updates, peak 29,778 CPU cycles |
| Matched pre-death actor/world trace | 219,975 equal updates; first divergence in 235 scenarios is the intentional death change; 575 reference trajectories entirely match |
| Prior Warp Zone pipe regression | 5,544 descents across both PPUs and standard controllers, 2,403,072 priority observations |
| Native warp with waiting actor | 3 actual pipe transitions, actor returns with exactly one charged life |
| Prior vine/Spiny regression | 64 vine routes and 64 Spiny cases on old PPU; no wrong tiles or owners |
| Native flagpole regression | 192 descents/next screens, 12,252 CHR observations on old PPU |
| Distribution | Source-only rebuild, independent Xdelta decode, browser converter and local IPS round trip verified |

Fixtures introduce controlled positions, forms, enemy objects or level load requests; native collision, animation, death, timer, placement and area routines execute in the cartridge. No claim is made that every complete campaign route has been tested or that stock hardware has been retested for v1.2.0. The NES sprite limit remains enabled. Historical validation below is retained as version-specific evidence.

```sh
python3 build.py original.nes --both --output-dir build
python3 tools/audit_runtime.py --rom build/Mario_4P.nes --script tests/local_respawn.lua --ppu old --timeout 350 --stall-timeout 35
python3 tools/audit_runtime.py --rom build/Mario_4P.nes --script tests/local_respawn.lua --ppu new --timeout 350 --stall-timeout 35
SELECTOR_MAX_PORTS=2 python3 tools/audit_runtime.py --rom build/Mario_4P.nes --script tests/local_respawn.lua --players 2 --fourscore 0 --timeout 350 --stall-timeout 35
RESPAWN_EDGE=1 RESPAWN_PARTY=4321 python3 tools/audit_runtime.py --rom build/Mario_4P.nes --script tests/local_respawn.lua
RESPAWN_FIREBAR=1 RESPAWN_PARTY=4321 python3 tools/audit_runtime.py --rom build/Mario_4P.nes --script tests/local_respawn.lua
RESPAWN_PIPE=1 RESPAWN_PARTY=4321 python3 tools/audit_runtime.py --rom build/Mario_4P.nes --script tests/local_respawn.lua
```

## v1.1.4 validation record — 2026-12-13

A physical NES playtest of v1.1.3 exposed sprites drawn in front of Warp Zone pipes in Worlds 1-2 and 4-2. FCEUX reproduced the foreground draw. The optimized Mario/Luigi terrain tail cleared the priority bit set by the pipe handler during the same update. The fix preserves that bit during vertical descent. The pipe handshake also uses the two actors currently in context so a lone actor in either identity pair can start the warp.

| Automated tests on the v1.1.4 cartridge | Result |
| --- | ---: |
| World 1-2 destinations | 2, 3, 4 |
| World 4-2 destinations | 5 via the roof, 6–8 via the vine room |
| Ordered controller assignments | 64 in each FCEUX PPU, 16 with standard controllers |
| Pipe descents in Small, Super and Fire forms | 5,544 |
| Render verification | Background priority on every visible sprite record of each descending actor |
| Destination verification | Correct world playable, character forms, lives, scores and coins retained |
| Stock NTSC cadence | 810 scenarios, 220,210 sampled frames, zero missed updates, peak 29,778 CPU cycles |
| Other regressions | Menu, ordered status HUD, pause, Spiny, shared vine, flagpole descent and Mario solo |

Each fixture loads the original area data at a checkpoint. The World 5 route runs over the ceiling and activates the native scroll marker. Inputs trigger real pipe contact, descent and destination transitions. Every occupied identity pair is tested as the initiating pair, with all other selected actors carried into the destination. Captures from both underground and outdoor Warp Zones show the pipe masking Mario below the rim. The stock hardware sprite limit is enabled. A physical retest of v1.1.4 remains pending.

```sh
python3 build.py original.nes --both --output-dir build
python3 tools/audit_runtime.py --rom build/Mario_4P.nes --script tests/warp_pipe_priority.lua --ppu old --timeout 600 --stall-timeout 60
python3 tools/audit_runtime.py --rom build/Mario_4P.nes --script tests/warp_pipe_priority.lua --ppu new --timeout 600 --stall-timeout 60
SELECTOR_MAX_PORTS=2 python3 tools/audit_runtime.py --rom build/Mario_4P.nes --script tests/warp_pipe_priority.lua --players 2 --fourscore 0 --timeout 240 --stall-timeout 60
```

The source-only rebuild, Xdelta3 decoder and Pages converter produce SHA-256 `b0d6901a4efd09acae668956c5d6985d74bdea8bf7f035d770704a54c61b33fb` from the verified original USA Rev 1 ROM.

## v1.1.3 validation record — 2026-12-12

The maintainer requested a visual redesign of the Toad and Peach flagpole grip rather than upright climbing frames. The new images show bent legs and a semi-seated side view with two dedicated phases in each form. The native descent, OAM geometry and simulation remain in place. Physical NES retest is pending.

Output SHA-256: `aa0c46aab861a315d4b7eef22025813e68dc5955a802fc1defda5a4f7d8f6ff9`.

| Automated checks on v1.1.3 | Result |
| --- | ---: |
| Native flagpole descents (4 + 12 + 24 + 24 ordered parties, three forms, both PPUs; standard controllers) | 432 / 432 |
| Actual mapped extra-character CHR samples | 26,316 correct |
| Native flagpole-to-next-level transitions | 192 |
| Selector, score / coins / HUD, controls and Fire-form death | 64 + 64 + 16 assignments |
| Native time-bonus ownership | 768 awards |
| Visible intermission portrait pixel comparisons | 318,129 |
| Prior vine and Spiny regression | 64 + 64 + 16 assignments |
| Matched stock-NTSC timing | 810 scenarios, zero missed updates |
| Sampled frames / peak sampled CPU cycles | 220,210 / 29,760 |
| Actor and world simulation traces | All ten timing suites match |
| Original Mario solo replay | Byte-identical trace |

[Toad actual descent](media/gameplay/flag-toad-v1.1.3.gif) · [Peach actual descent](media/gameplay/flag-peach-v1.1.3.gif). Each GIF is made from consecutive FCEUX frames of the exact cartridge, slowed for inspection. The capture run was repeated and all 390 source frames matched byte for byte.

The sprite layout compiler allocates 252 of 256 1 KiB CHR banks before the two dedicated portrait banks at $FE/$FF. Four collision-safe layouts are available for each character. Fire-small walking, swimming, climbing, skidding and jumping combinations cannot be selected by the native form-dependent pose selector, so their art aliases the neutral small poses; the death and morph poses remain available. The new marker is resolved only for scripted flag contact and restores native climb geometry. The validation does not imply that the physical NES sprite limit is removed or that every level has been played through.

## Reproduce v1.1.3

```sh
python3 build.py original.nes --both --output-dir build
SELECTOR_FIXTURES=1 SELECTOR_DEATH_FORM=fire python3 tools/audit_runtime.py --rom build/Mario_4P.nes --players 4 --ppu old --script tests/character_selection.lua --timeout 220 --stall-timeout 35
FLAG_NEXT_LEVEL=1 python3 tools/audit_runtime.py --rom build/Mario_4P.nes --players 4 --ppu new --script tests/flagpole_order.lua --timeout 300 --stall-timeout 35
FLAG_CAPTURE=1 python3 tools/audit_runtime.py --rom build/Mario_4P.nes --players 4 --script tests/flagpole_order.lua --timeout 120 --stall-timeout 35
SOLO_SELECTOR=1 python3 tools/audit_runtime.py --rom build/Mario_4P.nes --players 1 --script tests/original_solo.lua
```

Repeat the selector and flagpole suites with the other PPU and `SELECTOR_MAX_PORTS=2 --players 2 --fourscore 0` for standard controllers. For the original solo comparison, run the same solo script with `SOLO_LAYOUT=original` against the original ROM and compare `solo.csv`. As in v1.1.2, the cumulative Xdelta, source-only build and independent Web decoder reproduce the same output SHA-256.

## v1.1.2 validation record — 2026-12-12

The maintainer reported static Toad/Peach flagpole poses, identity-positioned HUD and life-screen fields, and intermittent portrait distortion on the NES. That build corrects presentation order without changing the native simulation identity. Physical retest of v1.1.2 remains pending.

Output SHA-256: `b16eb2771999bf3d073a9d256f4e00d6f54aa51d4c0da389389b90f1a20d38dd`.

| Automated checks on v1.1.2 | Result |
| --- | ---: |
| Selector, ordered HUD, pause, events and Fire-form death | 64/64 old PPU; 64/64 new PPU; 16/16 standard controllers |
| Active-controller checks | 420 |
| Native flagpole descents, all three forms | 192 old PPU + 192 new PPU + 48 standard controllers |
| Actual extra-character flagpole CHR observations | 26,316; both poses correct |
| Native flagpole-to-next-level transitions | 192 |
| Visible intermission portrait pixel comparisons | 318,129 |
| Targeted post-transition gameplay palette checks | 12 form/party scenarios |
| Native time-bonus ownership | 768 awards |
| Prior Warp Zone pipe regression | 5,544 descents across both PPUs and standard controllers, 2,403,072 priority observations |
| Native warp with waiting actor | 3 actual pipe transitions, actor returns with exactly one charged life |
| Prior vine/Spiny regression | 64/64 old PPU; 64/64 new PPU; 16/16 standard controllers |
| Matched stock-NTSC timing | 810 scenarios; 0 missed updates |
| Peak sampled CPU cycles | 29,760 |
| Actor / enemy / projectile traces | All ten timing suites match |
| Mario solo replay | Exact original trace |

The flagpole fixture uses the native World 1-1 area loader at a checkpoint just before the actual pole. It positions characters and selects forms; all collision, descent, castle walking, timer bonus, area loading and intermission routines are native. CHR comparisons read the mapped PPU patterns, not just a software animation index. The intermission test compares each visible portrait against its known-good menu pixel checksum for every visible frame, including individual deaths in Fire form. The life counter follows the same controller order; eliminated characters can leave their previously occupied slot blank. Normal 1/2-identity and compact HUD geometries are retained; controller position, not character, selects the field within each geometry.

The tests are not a complete campaign replay or a physical hardware certification. The NES eight-sprites-per-scanline limit and stock NTSC clock are retained.

### Reproduce v1.1.2

```sh
python3 build.py original.nes --output-dir build
SELECTOR_FIXTURES=1 SELECTOR_DEATH_FORM=fire python3 tools/audit_runtime.py --rom build/Mario_4P.nes --players 4 --ppu old --script tests/character_selection.lua --timeout 220 --stall-timeout 35
FLAG_NEXT_LEVEL=1 python3 tools/audit_runtime.py --rom build/Mario_4P.nes --players 4 --ppu new --script tests/flagpole_order.lua --timeout 300 --stall-timeout 35
```

Repeat the selector and flagpole suite with the other PPU, and with `SELECTOR_MAX_PORTS=2 --players 2 --fourscore 0` for standard controllers. The source-only build and both Xdelta3 and the Web decoder reproduce the same fingerprint.

## v1.1.1 validation record — 2026-12-11

The maintainer's physical NES playtest of v1.1.0 identified a stuck warp vine exit in World 4-2 (P1 Peach, P2 Mario) and abnormal Spiny graphics/flickering in World 4-1. Both failures were reproduced and corrected using controlled FCEUX scenarios. Physical confirmation of v1.1.1 remains pending.

Output SHA-256: `8f7f58dca0eeef379575644e87ead4d9fbd5494601fb02a76480edad8d44db5c`.

| Automated checks on v1.1.1 | Result |
| --- | ---: |
| World 4-2 genuine vine bump, climb, room entrance and resumed controls | 64/64 old PPU; 64/64 new PPU; 16/16 standard controllers |
| World 4-1 controlled native Spiny/egg drawing and OAM DMA | 64/64 old PPU; 64/64 new PPU; 16/16 standard controllers |
| Missing or overwritten Spiny records / incorrect original patterns | 0 / 0 (1,019,520 checked records) |
| Additional 64 warp tests per character form (Small, Super, Fire) | 192, preserving forms, lives, scores and coins |
| Selector/HUD/pause regression | 144 assignments; 420 active-controller checks |
| Native time bonus | 768 awards; no absent-player credit |
| Matched stock-NTSC timing scenarios | 810, zero missed updates |
| Peak sampled CPU cycles | 29,752 |
| Matched actor and enemy/projectile traces | All 10 timing suites |

The targeted vine fixture positions the party near the genuine World 4-2 vine block through the native area loader, then runs the actual block bump, vine generation and climbing routines. A successful run must enter the destination room (not just observe the destination pointer), finish both entrance tasks, retain all selected lives, and restore independent controller motion. The new PPU and standard-controller tests stagger the climbing inputs. The Spiny fixture places five native objects at three heights and tests their walking and egg animation states. It compares OAM ownership and final DMA records, and reads actual PPU patterns against the original input. It is not a full campaign playthrough.

The NES can display only eight sprites on any scanline. Legitimate flicker can still occur where actors and enemies compete for that limit; the fix removes avoidable OAM overwrites and incorrect tiles, not the hardware limit.

## Reproduce the new checks

```sh
python3 build.py original.nes --output-dir build
ORIGINAL_ROM="$PWD/original.nes" python3 tools/audit_runtime.py --rom build/Mario_4P.nes --players 4 --ppu old --script tests/warp_spiny.lua --timeout 180 --stall-timeout 30
ORIGINAL_ROM="$PWD/original.nes" VINE_CLIMB_STAGGER=12 python3 tools/audit_runtime.py --rom build/Mario_4P.nes --players 4 --ppu new --script tests/warp_spiny.lua --timeout 180 --stall-timeout 30
ORIGINAL_ROM="$PWD/original.nes" SELECTOR_MAX_PORTS=2 VINE_CLIMB_STAGGER=12 python3 tools/audit_runtime.py --rom build/Mario_4P.nes --players 2 --fourscore 0 --ppu old --script tests/warp_spiny.lua --timeout 90 --stall-timeout 30
```

Repeat the new-PPU test with `WARP_ONLY=1 VINE_FORM=0`, `1` or `2` to check each form and its retained score/coin data. The source-only reconstruction, native Xdelta3 decoder, and Web VCDIFF decoder produce identical bytes.

## Earlier release and regression checks

### v1.1.0 validation record — 2026-12-10

The maintainer tested the identified v1.1.0 cartridge image on a real Nintendo NES and initially reported that everything appeared to work. The later findings above supersede that observation. This is a physical playtest, not an exhaustive physical permutation test.

Output SHA-256: `2392d8157fd6afecdc0da028de675b970efc16c8a149c6e004f020ea5cf8b9f3`.

| Automated FCEUX checks | Result |
| --- | ---: |
| Ordered character/controller assignments, old and new PPU | 64/64 each |
| Without Four Score, 1–2 players | 16/16 |
| Active controller pause/resume and actor fixtures | 420 |
| Gameplay sprite checks | 1,686 |
| Native time bonus events | 768 |
| Menu stress frames | 40,000 |
| Matched stock-clock timing scenarios | 810, zero missed updates |
| Peak sampled CPU cycles | 29,752 |
| Original Mario solo replay comparisons | 7/7; all 4,138 trace rows match |

All 12 identity/form walk combinations passed. Native timer expiration passed for Toad, Peach and both extra-pair orders. Tests used stock NTSC clock and the eight-sprites-per-scanline limit. Complete campaign replay is outside this selector-focused validation.

## Reproduce

Use your verified original ROM and build with `python3 build.py original.nes --output-dir build`. FCEUX and Lua are required only for emulator testing.

```sh
SELECTOR_FIXTURES=1 SELECTOR_GAME_OVER=1 python3 tools/audit_runtime.py --rom build/Mario_4P.nes --players 4 --ppu old --script tests/character_selection.lua --timeout 260 --stall-timeout 30
```

Repeat for the new PPU and for standard controllers (SELECTOR_MAX_PORTS=2, --fourscore 0). Use SELECTOR_BONUS_ONLY=1 for the 64 controlled native bonus fixtures. The test includes known-good portrait checksums; no external reference capture is required.

On real hardware, use a compatible mapper-26 / VRC6b cartridge setup. Four Score is optional for one or two players, required for three or four. No overclocking.
