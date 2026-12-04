"""Orchestrate the fixed production cartridge link."""

from pathlib import Path

from .image import CartridgeImage
from .layout import (
    PLAYER_CONTACT_ENTRY_START,
    PLAYER_CONTACT_ENTRY_END,
    NATIVE_FRAME_CALLS_START,
    NATIVE_FRAME_CALLS_END,
    BALANCE_CALLS,
    ATTRACT_DRAW,
    SCORE_DIGIT_GATE,
    PAIR_HUD_STORES,
    FRAME_EMPTY_ENEMY_GATE,
    SHOT_STATE_BRANCHES,
    SHOT_ENEMY_GATE,
    BRICK_RESPONSE,
    ENEMY_BOX_ACTOR,
    BACKGROUND_BOX_ACTOR,
    BACKGROUND_PROBE_GATE,
    PAIR_DRAW_ENTRY,
    PLAYER_PALETTE_CALL,
    PLAYER_CLIP_GATE,
    FIRE_PALETTE_ENTRY,
    OFFSCREEN_GATE,
    FIREBAR_PALETTE_GATE,
    FIREBAR_EXTRA_TAIL,
    VISIBLE_ENEMY_GATE,
    HUD_TIMING_SPRITE,
    ATTRACT_CAMERA,
    ACTOR_TERRAIN_GATE,
    PLATFORM_CAPTURE_CALL,
    DEMO_CLEAR_CALLS,
    VERTICAL_ENTRY_SITES,
    SPRING_CALLS,
    BUBBLE_DISPATCH_START,
    BUBBLE_DISPATCH_END,
    DEMO_WORKER_START,
    DEMO_CLEAR_START,
    DEMO_SPRING_START,
    DEMO_SPRING_END,
)
from .mapper import seed_mapper
from .native_link import link_graphics_and_collision, link_native_routines
from .payload_banks import install_fixed_engine, install_payload_banks
from .wram_link import link_wram


def native_reservations() -> list[tuple[int, int]]:
    reservations = [
        ATTRACT_DRAW,
        SCORE_DIGIT_GATE,
        FRAME_EMPTY_ENEMY_GATE,
        SHOT_ENEMY_GATE,
        BRICK_RESPONSE,
        BACKGROUND_PROBE_GATE,
        PAIR_DRAW_ENTRY,
        PLAYER_PALETTE_CALL,
        PLAYER_CLIP_GATE,
        FIRE_PALETTE_ENTRY,
        OFFSCREEN_GATE,
        FIREBAR_EXTRA_TAIL,
    ]
    reservations.extend((PAIR_HUD_STORES, HUD_TIMING_SPRITE))
    reservations.append(FIREBAR_PALETTE_GATE)
    reservations.append(VISIBLE_ENEMY_GATE)
    reservations.extend(((address, address + 3) for address, _ in SPRING_CALLS))
    reservations.extend(((start, end) for start, end, _ in VERTICAL_ENTRY_SITES))
    reservations.extend((ATTRACT_CAMERA, ACTOR_TERRAIN_GATE))
    reservations.append(PLATFORM_CAPTURE_CALL)
    from native_shot_batch import SHOT_CALLERS
    reservations.append(SHOT_CALLERS)
    reservations.append(SHOT_STATE_BRANCHES)
    reservations.extend((ENEMY_BOX_ACTOR, BACKGROUND_BOX_ACTOR))
    reservations.append((NATIVE_FRAME_CALLS_START, NATIVE_FRAME_CALLS_END))
    reservations.extend(((call, call + 3) for call, _ in BALANCE_CALLS))
    reservations.append((PLAYER_CONTACT_ENTRY_START, PLAYER_CONTACT_ENTRY_END))
    reservations.append((BUBBLE_DISPATCH_START, BUBBLE_DISPATCH_END))
    reservations.append((DEMO_WORKER_START, DEMO_CLEAR_START))
    reservations.append((DEMO_CLEAR_START, DEMO_SPRING_START))
    reservations.extend(((address, address + 3) for address in DEMO_CLEAR_CALLS))
    reservations.append((DEMO_SPRING_START, DEMO_SPRING_END))
    return reservations


def link_rom(cartridge, output: Path, assembler: str) -> bytearray:
    rom, reservations = seed_mapper(cartridge, output, assembler, native_reservations())
    image = CartridgeImage(rom, reservations)
    engine_symbols = install_fixed_engine(rom, output, assembler)
    install_payload_banks(image, output, assembler, engine_symbols)
    link_native_routines(image, cartridge, output, assembler, engine_symbols)
    link_graphics_and_collision(image, output, assembler, engine_symbols)
    link_wram(image, output, assembler, engine_symbols)
    if len(rom) != 327696:
        raise ValueError('Unexpected ROM size')
    fixed_prg = 16 + 7 * 8192
    if (rom[fixed_prg + 0x1DFB], rom[fixed_prg + 0x1E0E]) != (0x01, 0x61):
        raise ValueError('Priority scheduling requires mode 6 to read the resident terrain queue')
    return rom
