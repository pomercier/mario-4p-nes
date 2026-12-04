"""Checked writes to a banked VRC6b cartridge image."""

from dataclasses import dataclass


HEADER_SIZE = 16
PRG_BANK_SIZE = 0x2000
CPU_BANK_BASES = (0x8000, 0xC000, 0xC000, 0xC000, 0x8000, 0xA000, 0xC000, 0xE000)


@dataclass
class CartridgeImage:
    data: bytearray
    reservations: list[tuple[int, int]]

    def replace_native(self, bank: int, address: int, expected: bytes, code: bytes) -> None:
        if not 0 <= bank < len(CPU_BANK_BASES):
            raise ValueError(f'Invalid PRG bank {bank}.')
        within_bank = address - CPU_BANK_BASES[bank]
        offset = HEADER_SIZE + bank * PRG_BANK_SIZE + within_bank
        if len(expected) != len(code) or not 0 <= within_bank <= PRG_BANK_SIZE - len(code):
            raise ValueError('Native code replacement must preserve its bank allocation.')
        if self.data[offset:offset + len(expected)] != expected:
            raise ValueError(f'Unexpected instruction at bank {bank} ${address:04X}')
        self.data[offset:offset + len(code)] = code

    def place_reserved(self, start: int, end: int, code: bytes) -> None:
        lo, hi = HEADER_SIZE + start, HEADER_SIZE + end
        if not any(first <= lo < hi <= last for first, last in self.reservations):
            raise ValueError(f'No reserved PRG window at ${start:04X}–${end:04X}')
        if len(code) != end - start:
            raise ValueError(f'Assembly must fill PRG window ${start:04X}–${end:04X}')
        self.data[lo:hi] = code
