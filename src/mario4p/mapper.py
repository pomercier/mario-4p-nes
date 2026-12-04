"""Seed cartridge regions and verify reserved linker windows."""

from pathlib import Path
from .assembler import assemble
from .layout import (
    ENGINE_BASE,
    ENGINE_LIMIT,
    ENGINE_HOOKS,
    OAM_RECYCLER_WINDOWS,
    COMPACT_HUD_START,
    FIREBAR_DISPATCH_START,
    FIREBAR_DISPATCH_END,
    SPRING_WORKER_START,
    SPRING_WORKER_END,
    BOX_OVERLAP_START,
    BOX_OVERLAP_END,
    CONTACT_MISS_START,
    CONTACT_MISS_END,
    POWERUP_PICKUP_START,
    POWERUP_PICKUP_END,
    AXE_BRIDGE_START,
    AXE_BRIDGE_END,
    HORIZONTAL_MOTION_START,
    HORIZONTAL_MOTION_END,
    COIN_TALLY_START,
    COIN_TALLY_END,
    engine_hook_offset,
)
from .paths import ROOT


def describe_unresolved_mapper_input(gaps, header_size, chr_offset):
    """Report unresolved bytes by PRG bank and CHR."""
    prg = [(start - header_size, end - header_size) for start, end in gaps if start < chr_offset]
    chr_bytes = sum((end - start for start, end in gaps if start >= chr_offset))
    details = [f'PRG: {sum((end - start for start, end in prg))} bytes in {len(prg)} spans', f'CHR: {chr_bytes} bytes']
    for bank in range(8):
        lo, hi = (bank * 8192, (bank + 1) * 8192)
        count = sum((max(0, min(end, hi) - max(start, lo)) for start, end in prg))
        if count:
            details.append(f'bank {bank}: {count} PRG bytes')
    return 'Autonomous build has unresolved input: ' + '; '.join(details)

def merge_mapper_write_windows(file_ranges):
    """Coalesce overlapping or adjacent half-open ROM write windows."""
    reserved_writes = []
    for start, end in sorted(file_ranges):
        if reserved_writes and start <= reserved_writes[-1][1]:
            previous_start, previous_end = reserved_writes[-1]
            reserved_writes[-1] = (previous_start, max(previous_end, end))
        else:
            reserved_writes.append((start, end))
    return reserved_writes

def seed_mapper(cartridge, output: Path, assembler: str, link_reservations):
    """Seed the mapper from the original cartridge and validate linker coverage."""
    from original_cartridge import HEADER_SIZE, LEGACY_CHR_OFFSET, unresolved_mapper_regions

    prg_reservations = (
        (0x0E3E, 0x0EA4), (0x8453, 0x846F), (0x8470, 0x8490),
        (0x8D46, 0x8D88), (0x8D8C, 0x8DBB), (0xB5DC, 0xB5FD),
        (0xD7FA, 0xD855), (0xE657, 0xE696), (ENGINE_BASE, ENGINE_LIMIT),
        (0xFEA0, 0xFEEE), (COMPACT_HUD_START, 0x8D46),
        (FIREBAR_DISPATCH_START, FIREBAR_DISPATCH_END),
        (POWERUP_PICKUP_START, POWERUP_PICKUP_END),
        (AXE_BRIDGE_START, AXE_BRIDGE_END),
        (HORIZONTAL_MOTION_START, HORIZONTAL_MOTION_END),
        (COIN_TALLY_START, COIN_TALLY_END), (0xCEEF, 0xCF30),
        (SPRING_WORKER_START, SPRING_WORKER_END),
        (BOX_OVERLAP_START, BOX_OVERLAP_END), (CONTACT_MISS_START, CONTACT_MISS_END),
        (0xCE67, 0xCEB3), (0xCEB3, 0xCEEF), (0xE440, 0xE471),
        *OAM_RECYCLER_WINDOWS, *link_reservations,
    )
    hook_offsets = [engine_hook_offset(bank, address) for bank, address, _, _ in ENGINE_HOOKS]
    file_reservations = [(HEADER_SIZE + start, HEADER_SIZE + end) for start, end in prg_reservations]
    file_reservations.extend(((offset, offset + 3) for offset in hook_offsets))
    reserved_writes = merge_mapper_write_windows(file_reservations)
    gaps = unresolved_mapper_regions(generated_chr=True, replaced_prg=reserved_writes)
    if gaps:
        raise ValueError(describe_unresolved_mapper_input(gaps, HEADER_SIZE, LEGACY_CHR_OFFSET))
    bank0_source = ROOT / 'src/mapper_bank0.asm'
    bank0_program = output.with_suffix('.bank0-services.bin')
    assemble(assembler, bank0_source, bank0_program)
    boot_source = ROOT / 'src/mapper_boot.asm'
    boot_assembly = output.with_suffix('.mapper-boot.asm')
    boot_assembly.write_text(cartridge.mapper_boot_source(boot_source.read_text()))
    boot_program = output.with_suffix('.mapper-boot.bin')
    assemble(assembler, boot_assembly, boot_program)
    video_source = ROOT / 'src/mapper_video.asm'
    video_program = output.with_suffix('.mapper-video.bin')
    assemble(assembler, video_source, video_program, cwd=video_source.parent)
    rom = cartridge.seed_legacy_layout(
        bank0_program.read_bytes(), boot_program.read_bytes(), video_program.read_bytes(),
    )
    return rom, reserved_writes
