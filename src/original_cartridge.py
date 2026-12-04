"""Read the cartridge regions reused by the build from the user's input."""

from dataclasses import dataclass
from character_graphics import MENU_PEACH, MENU_TOAD, matrix, tiles
from mapper_geometry import geometry_adapters
from native_actor import ACTOR_WORKERS
from native_air_motion import AIR_WORKERS
from native_area import AREA_WORKERS
from native_enemy_spawn import SPAWN_SPAN, relocate_enemy_spawn
from native_relocations import NATIVE_DISPATCH_TABLES, NATIVE_RELOCATIONS
from title_packets import (
    AMPERSAND_TILE, CREDIT_FIRST_TILE, CREDIT_SYMBOL_TILE, TITLE_PRG_END, TITLE_PRG_START,
    ampersand_glyph, compose, credit_glyphs,
)

HEADER_SIZE = 16
PRG_SIZE = 32 * 1024
CHR_SIZE = 8 * 1024
CHR_BANK_SIZE = 1024
BACKGROUND_CHR = slice(4 * CHR_BANK_SIZE, 7 * CHR_BANK_SIZE)
CHR_TILE_SIZE = 16
VRC6B_PRG_SIZE = 64 * 1024
VRC6B_CHR_SIZE = 256 * 1024
VRC6B_HEADER = bytes.fromhex("4e45531a 0420 a010 0100 0000 0000 0000")
LEGACY_MAPPER_HEADER = bytes.fromhex("4e45531a 0410 8010 0000 0000 0000 0000")
LEGACY_CHR_SIZE = 128 * 1024
LEGACY_CHR_OFFSET = HEADER_SIZE + VRC6B_PRG_SIZE

# These extra PRG banks hold project code assembled during the build. They
# start erased regardless of the contents of the user's original cartridge.
ASSEMBLY_PRG_BANKS = slice(8192, 4 * 8192)
ASSEMBLY_PRG_RESERVATIONS = ((0x1079, 0x2000), (ASSEMBLY_PRG_BANKS.start, ASSEMBLY_PRG_BANKS.stop))
BANK0_SERVICE_SPANS = ((0, 2), (0x0D23, 0x0E3E), (0x0EA4, TITLE_PRG_START))
MAPPER_BOOT_START = 0xFE1D
MAPPER_BOOT_END = 0x10000
# The IRQ's CHR callback is linked after compiling the engine.
MAPPER_BOOT_SPANS = ((MAPPER_BOOT_START, 0xFEA0), (0xFEEE, 0xFF41), (0xFF44, MAPPER_BOOT_END))
VRAM_TABLE_START = 0xFDF5
VRAM_TABLE_END = MAPPER_BOOT_START
VIDEO_DECODER_START = 0x8CC8
VIDEO_DECODER_END = 0x8D1D
VIDEO_SERVICE_SPANS = (
    (0x8015, 0x8017),
    (0x802E, 0x8031),
    (0x8042, 0x8060),
    (0x8099, 0x809C),
    (0x80C5, 0x80D1),
    (0x80EC, 0x80EE),
    (0x8117, 0x811F),
    (0x8127, 0x8145),
    (0x8159, 0x8161),
    (0x8170, 0x8174),
    (0x81AC, 0x81C6),
    (0x81E1, 0x820F),
    (0x8259, 0x825B),
    (0x8297, 0x82C3),
    (0x82F7, 0x82FD),
    (0x832B, 0x832D),
    (0x8340, 0x8343),
    (0x835A, 0x8360),
    (0x839C, 0x83D2),
    (0x83FF, 0x8401),
    (0x841B, 0x8421),
    (0x843C, 0x8442),
    (0x846D, 0x8470),
    (0x84B0, 0x84BA),
    (0x84EF, 0x8505),
    (0x8578, 0x8587),
    (0x8595, 0x859F),
    (0x85CB, 0x85CD),
    (0x8635, 0x863A),
    (0x8648, 0x8658),
    (0x8691, 0x86F7),
    (0x8726, 0x872E),
    (0x8BE2, 0x8BE9),
    (VIDEO_DECODER_START, VIDEO_DECODER_END),
    (0x8D1D, 0x8D25),
    (0x8DBA, 0x8DBF),
    (0x8DD2, 0x8DDC),
    (0x8DDF, 0x8E0C),
    (0x8E66, 0x8E6D),
    (0x8EA4, 0x8EA7),
    (0x8EBA, 0x8EBC),
    (0x8ED3, 0x8ED5),
    (0x8EFC, 0x8EFD),
    (0x8F17, 0x8F71),
    (0x8FB0, 0x8FBB),
    (0x8FCE, 0x8FE0),
    (0x8FF0, 0x9007),
    (0x902F, 0x9034),
    (0x904F, 0x909C),
    (0x90B0, 0x90B4),
    (0xACBF, 0xACD4),
    (0xACE5, 0xACFD),
    (0xAD07, 0xAD0B),
    (0xAD0E, 0xAD1B),
    (0xAD1E, 0xAD4C),
    (0xAD6C, 0xAD70),
    (0xAD70, 0xAD88),
    (0xADA2, 0xADAF),
    (0xADAF, 0xADB8),
    (0xADB8, 0xADDD),
    (0xAE37, 0xAE3F),
    (0xAE92, 0xAE99),
    (0xAEBE, 0xAF4F),
    (0xAF51, 0xAFBB),
    (0xAFC9, 0xAFCB),
    (0xAFDF, 0xAFF7),
    (0xB002, 0xB0EF),
    (0xB0FF, 0xB173),
    (0xB199, 0xB223),
    (0xB234, 0xB237),
    (0xB33A, 0xB366),
    (0xB38A, 0xB394),
    (0xB50F, 0xB570),
    (0xB587, 0xB59E),
    (0xB5A5, 0xB5DC),
    (0xB5FD, 0xB604),
    (0xB607, 0xB631),
    (0xB643, 0xB666),
    (0xB69E, 0xB73F),
    (0xB7CE, 0xB863),
    (0xB867, 0xB8E9),
    (0xB984, 0xB989),
    (0xB9DA, 0xB9DC),
    (0xB9E9, 0xB9EB),
    (0xBA08, 0xBA0B),
    (0xBA21, 0xBA2F),
    (0xBA59, 0xBA5F),
    (0xBAAA, 0xBAAD),
    (0xBAFE, 0xBB0C),
    (0xBB66, 0xBB71),
    (0xBB86, 0xBB8A),
    (0xBB94, 0xBB99),
    (0xBBD6, 0xBBD8),
    (0xBC3C, 0xBC44),
    (0xBC5E, 0xBC60),
    (0xBCB7, 0xBCBA),
    (0xBCC0, 0xBCC9),
    (0xBCE3, 0xBCE5),
    (0xBCED, 0xBCF0),
    (0xBD15, 0xBD18),
    (0xBD24, 0xBD28),
    (0xBD37, 0xBD6E),
    (0xBD86, 0xBD88),
    (0xBDA9, 0xBDAB),
    (0xBDDC, 0xBE0A),
    (0xBE1D, 0xBE20),
    (0xBE48, 0xBE4A),
    (0xBE6E, 0xBE77),
    (0xBEA8, 0xBEC5),
    (0xBF06, 0xBF10),
    (0xBF31, 0xBF3D),
    (0xBF7B, 0xBF8B),
    (0xBF99, 0xBFA1),
    (0xBFB4, 0xBFB5),
    (0xC070, 0xC08D),
    (0xC12D, 0xC148),
    (0xC18A, 0xC18B),
    (0xC279, 0xC27B),
    (0xC359, 0xC35B),
    (0xC373, 0xC375),
    (0xC387, 0xC394),
    (0xC3D8, 0xC3DB),
    (0xC437, 0xC43F),
    (0xC477, 0xC47F),
    (0xC4BD, 0xC4BF),
    (0xC4D9, 0xC4E0),
    (0xC501, 0xC50D),
    (0xC534, 0xC540),
    (0xC56B, 0xC575),
    (0xC58E, 0xC5BB),
    (0xC880, 0xC88B),
    (0xC8CC, 0xC8CE),
    (0xC93D, 0xC93E),
    (0xC99A, 0xCA0C),
    (0xCAE2, 0xCAF2),
    (0xCB03, 0xCB0F),
    (0xCB19, 0xCB1B),
    (0xCB58, 0xCB5B),
    (0xCB88, 0xCB8B),
    (0xCC33, 0xCC37),
    (0xCC54, 0xCC6C),
    (0xCCBA, 0xCCC0),
    (0xCCDD, 0xCCDE),
    (0xCDD0, 0xCE17),
    (0xCF37, 0xCF4E),
    (0xD021, 0xD05C),
    (0xD13B, 0xD146),
    (0xD298, 0xD29C),
    (0xD2B3, 0xD302),
    (0xD321, 0xD32A),
    (0xD337, 0xD341),
    (0xD3AF, 0xD3B8),
    (0xD3D8, 0xD3DA),
    (0xD3E9, 0xD3EE),
    (0xD498, 0xD6EA),
    (0xD715, 0xD789),
    (0xD7F6, 0xD7FA),
    (0xD8E2, 0xD924),
    (0xD930, 0xD932),
    (0xD96D, 0xDB9D),
    (0xDBE8, 0xDBEB),
    (0xDC40, 0xDC42),
    (0xDC72, 0xDC78),
    (0xDCB6, 0xE000),
    (0xE018, 0xE031),
    (0xE05E, 0xE0BF),
    (0xE121, 0xE1FD),
    (0xE262, 0xE264),
    (0xE27B, 0xE27E),
    (0xE2C0, 0xE2C6),
    (0xE2F0, 0xE2F2),
    (0xE318, 0xE31B),
    (0xE334, 0xE337),
    (0xE34A, 0xE351),
    (0xE363, 0xE369),
    (0xE39A, 0xE39C),
    (0xE3B2, 0xE3B9),
    (0xE3C6, 0xE3CA),
    (0xE471, 0xE473),
    (0xE4A8, 0xE4BA),
    (0xE4C0, 0xE4C2),
    (0xE4E6, 0xE50B),
    (0xE526, 0xE529),
    (0xE5FA, 0xE607),
    (0xE652, 0xE654),
    (0xE6A4, 0xE6AB),
    (0xE743, 0xE74D),
    (0xE79D, 0xE7A2),
    (0xE7AD, 0xE7B9),
    (0xE7D2, 0xE7D5),
    (0xE7F4, 0xE809),
    (0xE81B, 0xE82D),
    (0xE836, 0xE852),
    (0xE891, 0xE895),
    (0xE8B4, 0xE8BC),
    (0xE8DB, 0xE8E0),
    (0xEADB, 0xEAEC),
    (0xEB2E, 0xEB31),
    (0xEB7A, 0xEB7C),
    (0xEC32, 0xEC35),
    (0xEC49, 0xEC50),
    (0xEC87, 0xEC8A),
    (0xED4E, 0xED50),
    (0xED64, 0xED93),
    (0xEDA4, 0xEDA8),
    (0xEDBB, 0xEDBC),
    (0xEDD2, 0xEDD7),
    (0xEE54, 0xEE59),
    (0xEEB2, 0xEEB4),
    (0xEED1, 0xEEEC),
    (0xEF16, 0xEF49),
    (0xEFC3, 0xEFD4),
    (0xF0CD, 0xF0E0),
    (0xF0ED, 0xF110),
    (0xF122, 0xF136),
    (0xF152, 0xF197),
    (0xF19A, 0xF19C),
    (0xF19F, 0xF1D4),
    (0xF1D4, 0xF215),
    (0xF233, 0xF239),
    (0xF263, 0xF275),
    (0xF2BD, 0xF2CD),
    (0xF2F3, 0xF2F5),
    (0xF31D, 0xF331),
    (0xF343, 0xF348),
    (0xF3C9, 0xF3CC),
    (0xF3EF, 0xF3F2),
    (0xF419, 0xF41D),
    (0xF428, 0xF443),
    (0xF475, 0xF479),
    (0xF484, 0xF487),
    (0xF4A2, 0xF4F4),
    (0xF56F, 0xF586),
    (0xFDDB, 0xFDF5),
)
VIDEO_SERVICE_START = VIDEO_SERVICE_SPANS[0][0]
VIDEO_SERVICE_END = VIDEO_SERVICE_SPANS[-1][1]

BACKGROUND_PALETTE_START = 0x8B19
BACKGROUND_PALETTE_SIZE = 36
BACKGROUND_PALETTE_COUNT = 4
PALETTE_STREAM_SPAN = (BACKGROUND_PALETTE_START, 0x0CA4, 0xAF)

# Chunks of template banks whose tiles are carried over in place.
_ORIGINAL_CHR_TILES = (
    (1, 16, 24), (1, 27, 28), (1, 32, 64),
    (2, 0, 16), (2, 24, 30), (2, 32, 64),
    (3, 4, 64),
    (4, 0, 64), (5, 0, 64), (6, 0, 64),
    (7, 0, 44),
)
ORIGINAL_CHR_SPANS = tuple(
    (bank * CHR_BANK_SIZE + first * CHR_TILE_SIZE,
     bank * CHR_BANK_SIZE + end * CHR_TILE_SIZE)
    for bank, first, end in _ORIGINAL_CHR_TILES
)

# The two sprite palettes use the transparent-preserving index cycle
# 0, 2, 3, 1. The color tables in the player renderer use the same cycle.
PLAYER_PALETTE_TILES = (
    (0x000, 0x050), (0x058, 0x05B), (0x05C, 0x060),
    (0x090, 0x094), (0x09E, 0x0A0),
)
BLANK_TITLE_TILES = ((0x1EC, 0x1F0), (0x1F8, 0x1FF))
TEMPLATE_TILE_ALIASES = ((0x094, 0x0CD),)
# The top-left Toad tile is also used by the native page; keep the native
# copy here and generate only the other three parts of the menu pose.
MENU_SPRITE_TILES = ((0x095, 0x098, MENU_TOAD, 1), (0x0C0, 0x0C4, MENU_PEACH, 0))
CREDIT_TILES = (0x100 + CREDIT_FIRST_TILE, 0x100 + CREDIT_SYMBOL_TILE + 1)
TITLE_AMPERSAND = 0x100 + AMPERSAND_TILE
DERIVED_CHR_SPANS = tuple(
    (start * CHR_TILE_SIZE, end * CHR_TILE_SIZE)
    for start, end in PLAYER_PALETTE_TILES + BLANK_TITLE_TILES + (CREDIT_TILES,)
    + tuple((tile, tile + 1) for tile, _ in TEMPLATE_TILE_ALIASES)
    + tuple((start, end) for start, end, _, _ in MENU_SPRITE_TILES)
    + ((TITLE_AMPERSAND, TITLE_AMPERSAND + 1),)
)

# PRG offsets exclude both cartridge headers. The original sound driver and
# score data run at $8002 in bank 0. The compact layout skips two padding runs.
SOUND_SPANS = ((0x0002, 0x72D3, 0x222), (0x0224, 0x74F8, 0xA05),
               (0x0C29, 0x7F00, 0xFA))
# Absolute address operands and packed song header pointers in the relocated
# driver. The values themselves are read from the player's cartridge.
SOUND_REFERENCES = (
    0x005B, 0x007B, 0x007E, 0x0081, 0x0084, 0x00B8, 0x00BE, 0x00C6,
    0x00D6, 0x00F6, 0x0107, 0x0124, 0x013A, 0x0196, 0x019C, 0x01B8,
    0x01FE, 0x0201, 0x0256, 0x028B, 0x0292, 0x02EF, 0x02F2, 0x0320,
    0x034E, 0x0351, 0x0355, 0x0374, 0x0377, 0x03B9, 0x03BE, 0x03D8,
    0x03DB, 0x03F9, 0x0422, 0x0426, 0x042B, 0x0430, 0x0435, 0x043A,
    0x043F, 0x04A1, 0x04A4, 0x04A7, 0x04B7, 0x04BC, 0x04C2, 0x04DE,
    0x0509, 0x0516, 0x051B, 0x0521, 0x0537, 0x0558, 0x056B, 0x05B7,
    0x0601, 0x0628, 0x0632, 0x0636, 0x066B, 0x0670, 0x0676, 0x0680,
    0x0685, 0x0689, 0x068E, 0x0693, 0x0698, 0x069E, 0x06A3, 0x06A9,
    0x06AF, 0x06B5, 0x06BB, 0x06C1, 0x06C7, 0x06CD, 0x06D3, 0x06D9,
    0x06DF,
)
AREA_DATA_SPAN = (0x9A85, 0x1CB4, 0x1227)
AREA_POINTER_TABLES = (0x9AB5, 0x9AFD)
AREA_POINTER_COUNT = 34

# The area parser moved with its work-index variable and its indirect jump
# worker. Each pair in the map marks the first handler in a new placement.
AREA_PARSER_SPAN = (0x9315, 0x1525, 0x1CF)
AREA_PARSER_CALLS = (0x9342, 0x9356, 0x9359, 0x935F, 0x93D0, 0x93E6, 0x93FB, 0x944D)
AREA_PARSER_OBJECT_INDEX = (0x9362, 0x93A6, 0x9434)
AREA_PARSER_BACK_BRANCHES = (0x936D, 0x9372, 0x9377)
AREA_OBJECT_TABLE_START = 0x9457
AREA_OBJECT_TABLE_END = 0x94B5
AREA_HANDLER_PLACEMENTS = (
    (0x9645, 0x9435), (0x970D, 0x94FB), (0x97BA, 0x95A4), (0x9882, 0x9669),
    (0x98E5, 0x96CB), (0x9957, 0x973C), (0x99D0, 0x97B8), (0x99D7, 0x97BE),
    (0x9A01, 0x97E7), (0x9A3E, 0x9823), (0x9A50, 0x9834), (0x9A59, 0x983C),
    (0x9AB7, 0x9899), (0x9B0E, 0x98EF), (0x9B14, 0x98F4), (0x9B41, 0x9919),
)

ORIGINAL_PRG_SPANS = SOUND_SPANS + (
    # Bank 4: mode tasks, stage initialization and area assembly.
    (0x8145, 0x0341, 0x14), (0x8174, 0x0357, 0x22), (0x82FD, 0x04A1, 0x16),
    (0x847A, 0x0624, 0x29), (0x84CE, 0x0672, 0x1F),
    (0x859F, 0x076B, 0x2C), (0x85D5, 0x0797, 0x5B), (0x872E, 0x0B10, 0x194),
    PALETTE_STREAM_SPAN,
    (0x8BC8, 0x0D67, 0x15), (0x8BE9, 0x0D7A, 0xA3), (0x8E0C, 0x100A, 0x26),
    (0x8EFD, 0x1117, 0x1D),
    (0x90C7, 0x12DB, 0x121), AREA_PARSER_SPAN,
    AREA_DATA_SPAN,
    # Bank 5: player movement and object physics.
    (0xAE78, 0x3033, 0x17), (0xB30D, 0x3423, 0x2D),
    (0xB6CF, 0x3774, 0x15), (0xB900, 0x3935, 0x22), (0xBF47, 0x3F19, 0x24),
    # Bank 6: enemy, platform and collision handlers.
    (0xC099, 0x4060, 0x2D), (0xC0D3, 0x4093, 0x33),
    (0xC4E0, 0x4488, 0x21), (0xC540, 0x44DB, 0x23), SPAWN_SPAN,
    (0xCD5A, 0x4CC6, 0x77), (0xCFE9, 0x4F71, 0x1E),
    (0xD05C, 0x4FD4, 0x1A), (0xD387, 0x530E, 0x21), (0xD628, 0x556A, 0x21),
    (0xD79D, 0x5679, 0x30),
    (0xDACD, 0x596F, 0x26),
    # Fixed bank: background collisions, sprite tiles and geometry.
    (0xE041, 0x5E24, 0x1C), (0xE212, 0x5FA0, 0x22), (0xE473, 0x61F8, 0x35),
    (0xE60E, 0x63AA, 0x44), (0xE6B0, 0x6449, 0x93),
    (0xE7B9, 0x654E, 0x15), (0xE7D7, 0x6570, 0x1D), (0xE852, 0x65B3, 0x15),
    (0xE873, 0x6661, 0x1E), (0xE89D, 0x6691, 0x17), (0xE8C6, 0x66BD, 0x15),
    (0xE914, 0x6709, 0x34),
    (0xE949, 0x673E, 0x140), (0xEB92, 0x6990, 0x3B), (0xEC8A, 0x6A8A, 0x1E),
    (0xEC35, 0x6A37, 0x14), (0xECB6, 0x6AB6, 0x23), (0xECDA, 0x6ADA, 0x3D),
    (0xED2F, 0x6B2F, 0x1F), (0xED50, 0x6B50, 0x14), (0xEDBC, 0x6BCC, 0x16),
    (0xEE26, 0x6C37, 0x23), (0xEE73, 0x6C82, 0x37), (0xEEB9, 0x6CC9, 0x15), (0xEEEC, 0x6D22, 0x2A),
    (0xEF55, 0x6D75, 0x1E), (0xEF95, 0x6DB5, 0x2A), (0xEFD4, 0x6DF0, 0xF9),
    (0xF2F4, 0x7095, 0x1B), (0xF353, 0x70F5, 0x35), (0xF4C2, 0x7296, 0x1A),
)

# Unchanged native runs located within the relocated banked routines.
# These slices always come from the verified input at build time.
NATIVE_COPY_SPANS = (
    (0xEECE, 0x6D06, 3),
    (0xB69A, 0x374B, 4),
    (0x8630, 0x0755, 5), (0x8BDD, 0x0755, 5),
    (0xB863, 0x38B6, 4),
    (0x803C, 0x023F, 6),
    # Shared three-byte status test, semantically unchanged at the actor entry.
    (0xB03A, 0x5312, 9),
    # Bank 4.
    (0x8017, 0x0225, 0xC), (0x8057, 0x024C, 0x9), (0x8063, 0x0258, 0x5),
    (0x8094, 0x0289, 0x5), (0x811D, 0x031B, 0xB), (0x812C, 0x032A, 0x6),
    (0x8161, 0x0346, 0xF), (0x82ED, 0x0491, 0xA), (0x8313, 0x04B8, 0xB),
    (0x831E, 0x04C8, 0xB), (0x832D, 0x04D2, 0xF), (0x84BA, 0x065D, 0x12),
    (0x8587, 0x075A, 0xF), (0x85CD, 0x077B, 0x8), (0x863A, 0x07F2, 0xE),
    (0x8689, 0x0853, 0xB), (0x86A2, 0x083D, 0x8), (0x8D24, 0x0EFB, 0xE),
    (0x8D34, 0x0F0B, 0x6), (0x8DC2, 0x0FD4, 0xB), (0x8EAE, 0x10CC, 0xD),
    (0x8EBC, 0x10DA, 0x13), (0x8F8F, 0x1196, 0x8), (0x8FA2, 0x11A9, 0x5),
    (0x8FBA, 0x11BC, 0x11), (0x903D, 0x1224, 0xD), (0x909B, 0x12AF, 0xE),
    (0x90AB, 0x12BF, 0x5),
    # Bank 5.
    (0xAD8D, 0x2F54, 0xB), (0xADB0, 0x2FD5, 0x8), (0xADE1, 0x2F9A, 0x9),
    (0xADEC, 0x2FA5, 0x5), (0xAF04, 0x30A7, 0xB), (0xAF12, 0x30B5, 0xA),
    (0xAF1E, 0x30C1, 0xA), (0xAFD3, 0x3165, 0xC), (0xAFED, 0x317F, 0x9),
    (0xAFF7, 0x318A, 0x9), (0xB068, 0x31CD, 0xB), (0xB14B, 0x3280, 0xC),
    (0xB159, 0x328E, 0x5), (0xB173, 0x32A4, 0x7), (0xB17B, 0x32AC, 0x6),
    (0xB185, 0x32B6, 0x7), (0xB190, 0x32C1, 0x9), (0xB1A2, 0x32D1, 0x12),
    (0xB1BA, 0x32E9, 0x8), (0xB348, 0x345C, 0x9), (0xB60A, 0x6CE1, 0xC),
    (0xB631, 0x36F9, 0x8), (0xB68F, 0x3740, 0x9), (0xB699, 0x374A, 0x5),
    (0xB7C3, 0x384A, 0xC), (0xBAAD, 0x3ADA, 0xF), (0xBAE0, 0x3B0D, 0x5),
    (0xBAEF, 0x3B1C, 0x5), (0xBBDC, 0x3C10, 0x8), (0xBBE8, 0x3C1C, 0xB),
    (0xBC67, 0x3C97, 0xB), (0xBC82, 0x3CB2, 0x8), (0xBC8F, 0x3CBF, 0x7),
    (0xBC9B, 0x3CCB, 0x6), (0xBCA4, 0x3CD4, 0x5), (0xBCBA, 0x3CEA, 0x6),
    (0xBDC0, 0x3DB6, 0x8), (0xBE0A, 0x3DD2, 0x8), (0xBE20, 0x3DE7, 0x12),
    (0xBE34, 0x3DFB, 0x8), (0xBE4E, 0x3E13, 0x6), (0xBE61, 0x3E26, 0xC),
    (0xBEF3, 0x3EC3, 0xA), (0xBF12, 0x3EE4, 0x8), (0xBF1B, 0x3EED, 0x5),
    (0xBF3F, 0x3F11, 0x7), (0xBF76, 0x3F48, 0x5), (0xBFA1, 0x3F77, 0xF),
    (0xBFB5, 0x3F8C, 0xD),
    # Bank 6.
    (0xC08D, 0x4053, 0x8), (0xC108, 0x40C8, 0x8), (0xC27E, 0x4230, 0xA),
    (0xC728, 0x46AA, 0xA), (0xC871, 0x47F4, 0xA), (0xC88F, 0x4816, 0xA),
    (0xC8A8, 0x4830, 0xC), (0xC8E0, 0x4869, 0x9), (0xCA04, 0x4982, 0x6),
    (0xCA1A, 0x4998, 0x7), (0xCA27, 0x49A5, 0x8), (0xCE17, 0x4E46, 0x8),
    (0xCE2D, 0x4D75, 0x10), (0xCF51, 0x4ED4, 0x11), (0xD017, 0x4F9F, 0xA),
    (0xD11D, 0x5097, 0x6), (0xD12C, 0x50A6, 0x9), (0xD1AA, 0x511A, 0xB),
    (0xD1B9, 0x5129, 0xB), (0xD1CB, 0x513B, 0x6), (0xD2BC, 0x5227, 0x10),
    (0xD2D7, 0x523C, 0xB), (0xD2E2, 0x5249, 0xB), (0xD32A, 0x52BD, 0xD),
    (0xD5B1, 0x54F7, 0x8), (0xD5CB, 0x54D6, 0xF), (0xD5DE, 0x54EA, 0xA),
    (0xD5EA, 0x54F7, 0x8), (0xD6F8, 0x55E1, 0xA), (0xDD7E, 0x5BE0, 0xC),
    (0xDDA9, 0x5BFF, 0x8), (0xDDB6, 0x5C0C, 0x6), (0xDE25, 0x5C64, 0x5),
    (0xDE2C, 0x5C6B, 0xA), (0xDE3D, 0x5C7C, 0x8), (0xDE49, 0x5C88, 0x6),
    (0xDE54, 0x5C93, 0x7), (0xDEC5, 0x5CEA, 0xA), (0xDEE7, 0x5D0A, 0xA),
    (0xDF49, 0x5D5E, 0xB), (0xDF6D, 0x5D77, 0xA), (0xDF82, 0x5D8A, 0x9),
    (0xDF8D, 0x5D95, 0x5), (0xDFEC, 0x5DDE, 0xD),
    # Bank 7.
    (0xE0DC, 0x5EA3, 0x8), (0xE0E8, 0x5EAF, 0x9), (0xE0F5, 0x5EBC, 0x9),
    (0xE114, 0x5EDB, 0xD), (0xE193, 0x5F2F, 0xD), (0xE1A1, 0x5F3D, 0x7),
    (0xE1AA, 0x5F43, 0xA), (0xE1DD, 0x5F6F, 0x8), (0xE355, 0x60E1, 0x8),
    (0xE39B, 0x612C, 0x12), (0xE3D0, 0x6154, 0x5), (0xE3D9, 0x615D, 0x7),
    (0xE3E6, 0x616A, 0x8), (0xE42D, 0x61B5, 0x13), (0xE518, 0x629A, 0xE),
    (0xE52B, 0x62AF, 0x8), (0xE537, 0x62BB, 0x5), (0xE696, 0x6433, 0x9),
    (0xE7A2, 0x6540, 0xB), (0xE82C, 0x65F3, 0xA), (0xE8BB, 0x6D4B, 0xB),
    (0xE8E0, 0x66D5, 0xD), (0xE8F3, 0x66E7, 0x11), (0xEB70, 0x696D, 0xA),
    (0xEDEE, 0x6BFE, 0xD), (0xEE5D, 0x6C6C, 0xC), (0xEE6B, 0x6C7A, 0x6),
    (0xF1BF, 0x65B3, 0x8), (0xF2CD, 0x706D, 0x5), (0xF2E3, 0x7083, 0x9),
    (0xF312, 0x70B3, 0xA), (0xF331, 0x70D6, 0x9), (0xF33C, 0x70E1, 0x5),
    (0xF41D, 0x7273, 0xB), (0xF479, 0x7273, 0xB), (0xF4B4, 0x728A, 0xB),
    (0xF4E0, 0x72AF, 0xC), (0xF4EC, 0x72C2, 0x8),
)

RELOCATED_WORKER_SPANS = tuple(
    (destination, origin - 0x8000, size)
    for (destination, origin, size), _ in AREA_WORKERS + AIR_WORKERS
) + tuple(
    (worker.destination, worker.origin - 0x8000, worker.size)
    for worker in ACTOR_WORKERS + NATIVE_RELOCATIONS + NATIVE_DISPATCH_TABLES
)
SOURCE_PRG_SPANS = ORIGINAL_PRG_SPANS + NATIVE_COPY_SPANS + RELOCATED_WORKER_SPANS
GEOMETRY_ADAPTERS = geometry_adapters()
GENERATED_PRG_SPANS = (
    ASSEMBLY_PRG_RESERVATIONS + BANK0_SERVICE_SPANS + MAPPER_BOOT_SPANS
    + VIDEO_SERVICE_SPANS
    + tuple((start, start + len(code)) for start, code in GEOMETRY_ADAPTERS)
    + (
        (TITLE_PRG_START, TITLE_PRG_END),
        (VRAM_TABLE_START, VRAM_TABLE_END),
    )
)


def relocate_sound_address(address):
    for destination, source, size in SOUND_SPANS:
        if source <= address - 0x8000 < source + size:
            return address + destination - source
    raise ValueError(f"Unexpected sound reference ${address:04X}")


def relocate_area_parser(prg):
    destination, source, size = AREA_PARSER_SPAN
    parser = bytearray(prg[source:source + size])
    delta = destination - source - 0x8000
    for address in AREA_PARSER_CALLS:
        offset = address - destination
        target = int.from_bytes(parser[offset:offset + 2], 'little')
        parser[offset:offset + 2] = (target + delta).to_bytes(2, 'little')
    for address in AREA_PARSER_OBJECT_INDEX:
        parser[address - destination] = 0x0B
    for address in AREA_PARSER_BACK_BRANCHES:
        parser[address - destination] += 1
    # The new jump engine reads the same words immediately after its JSR.
    jump_operand = AREA_OBJECT_TABLE_START - destination - 2
    parser[jump_operand:jump_operand + 2] = (0x8C73).to_bytes(2, 'little')
    for address in range(AREA_OBJECT_TABLE_START, AREA_OBJECT_TABLE_END, 2):
        offset = address - destination
        target = int.from_bytes(parser[offset:offset + 2], 'little')
        native, mapped = next((native, mapped) for native, mapped in reversed(AREA_HANDLER_PLACEMENTS)
                              if native <= target)
        parser[offset:offset + 2] = (mapped + target - native).to_bytes(2, 'little')
    return parser


def frame_vram_tables():
    primary_queue = 0x0301
    terrain_queue = 0x0355
    backgrounds = tuple(BACKGROUND_PALETTE_START + index * BACKGROUND_PALETTE_SIZE
                        for index in range(BACKGROUND_PALETTE_COUNT))
    # Selector order is shared by the native mode controller and the NMI.
    switch_palettes = (0x8BC1, 0x8BA9, 0x8BB1, 0x8BB9)
    victory_messages = (0x8BEB, 0x8C17, 0x8C2E, 0x8C4D, 0x8C5E)
    streams = (primary_queue, *backgrounds, primary_queue - 1, terrain_queue, terrain_queue,
               *switch_palettes, 0, 0, *victory_messages)
    return (bytes(address & 0xFF for address in streams)
            + bytes(address >> 8 for address in streams)
            + bytes((0, terrain_queue - primary_queue)))


def mapper26_image(prg, chr_data):
    """Package the project's mapper 26 layout with one 8 KiB WRAM bank."""
    if len(prg) != VRC6B_PRG_SIZE or len(chr_data) != VRC6B_CHR_SIZE:
        raise ValueError("Expected 64 KiB PRG and 256 KiB CHR")
    return bytearray(VRC6B_HEADER + prg + chr_data)


@dataclass(frozen=True)
class OriginalCartridge:
    prg: bytes
    chr: bytes

    @classmethod
    def parse(cls, data):
        if len(data) != HEADER_SIZE + PRG_SIZE + CHR_SIZE:
            raise ValueError("Expected 32 KiB PRG and 8 KiB CHR")
        header = data[:HEADER_SIZE]
        if header[:6] != b"NES\x1a\x02\x01" or header[6] & 0xF4 or header[7] & 0xF0:
            raise ValueError("Expected an iNES mapper-0 cartridge without a trainer")
        chr_offset = HEADER_SIZE + PRG_SIZE
        return cls(data[HEADER_SIZE:chr_offset], data[chr_offset:])

    def install_prg(self, image):
        """Populate the proven original PRG spans before applying local fixes."""
        if len(image) < HEADER_SIZE + VRC6B_PRG_SIZE or image[4] != VRC6B_PRG_SIZE // 16384:
            raise ValueError("Destination has no room for the original PRG spans")
        for destination, source, size in ORIGINAL_PRG_SPANS + NATIVE_COPY_SPANS:
            start = HEADER_SIZE + destination
            image[start:start + size] = self.prg[source:source + size]
        # Keep the native background colors and assign the two player
        # palettes to the corresponding sprite-tile color indices.
        for index in range(BACKGROUND_PALETTE_COUNT):
            packet = HEADER_SIZE + BACKGROUND_PALETTE_START + index * BACKGROUND_PALETTE_SIZE
            player = packet + 3 + 16
            first, second, third = image[player + 1:player + 4]
            image[player + 1:player + 4] = bytes((third, first, second))
            image[player + 5:player + 8] = bytes((0x19, 0x30, 0x27))
        image[HEADER_SIZE + 0x8BC5] = 0x19
        for reference in SOUND_REFERENCES:
            start = HEADER_SIZE + reference
            original_address = int.from_bytes(image[start:start + 2], 'little')
            image[start:start + 2] = relocate_sound_address(original_address).to_bytes(2, 'little')
        parser_start, _, parser_size = AREA_PARSER_SPAN
        start = HEADER_SIZE + parser_start
        image[start:start + parser_size] = relocate_area_parser(self.prg)
        spawn_start, _, spawn_size = SPAWN_SPAN
        start = HEADER_SIZE + spawn_start
        image[start:start + spawn_size] = relocate_enemy_spawn(self.prg)
        for (destination, _, size), assemble in AREA_WORKERS + AIR_WORKERS:
            start = HEADER_SIZE + destination
            image[start:start + size] = assemble(self.prg)
        for worker in ACTOR_WORKERS + NATIVE_RELOCATIONS + NATIVE_DISPATCH_TABLES:
            start = HEADER_SIZE + worker.destination
            image[start:start + worker.size] = worker.link(self.prg)
        # Area tables originally hold separate low and high bytes. The banked
        # loader reads interleaved addresses into the same area/enemy streams.
        area_destination, area_source, _ = AREA_DATA_SPAN
        delta = area_destination - area_source - 0x8000
        for table in AREA_POINTER_TABLES:
            start = HEADER_SIZE + table
            midpoint = start + AREA_POINTER_COUNT
            lows = image[start:midpoint]
            highs = image[midpoint:midpoint + AREA_POINTER_COUNT]
            for index, (low, high) in enumerate(zip(lows, highs)):
                pointer = (high << 8) + low + delta
                offset = start + index * 2
                image[offset:offset + 2] = pointer.to_bytes(2, 'little')

    def install_background_chr(self, image):
        """Populate unchanged background banks using the mapper image header."""
        chr_offset = HEADER_SIZE + image[4] * 16384
        start = chr_offset + BACKGROUND_CHR.start
        end = chr_offset + BACKGROUND_CHR.stop
        if end > len(image):
            raise ValueError("Destination has no room for original background CHR")
        image[start:end] = self.chr[BACKGROUND_CHR]

    def mapper_boot_source(self, source):
        check = '.db ' + ','.join(f'${byte:02X}' for byte in self.prg[0x0002:0x002B])
        video = '.db ' + ','.join(f'${byte:02X}' for byte in self.prg[0x0034:0x0046])
        return source.replace('@ORIGINAL_RESET_CHECK@', check).replace('@ORIGINAL_RESET_VIDEO@', video)

    def seed_legacy_layout(self, bank0_services, mapper_boot, video_services):
        """Construct the source-derived regions of the mapper intermediate."""
        image = bytearray(LEGACY_MAPPER_HEADER)
        image.extend(b"\xff" * VRC6B_PRG_SIZE)
        image.extend(bytes(LEGACY_CHR_SIZE))
        self.install_prg(image)
        for address, code in GEOMETRY_ADAPTERS:
            start = HEADER_SIZE + address
            image[start:start + len(code)] = code
        if len(bank0_services) != TITLE_PRG_START:
            raise ValueError("Bank 0 services do not end at the title packets")
        for start, end in BANK0_SERVICE_SPANS:
            image[HEADER_SIZE + start:HEADER_SIZE + end] = bank0_services[start:end]
        if len(mapper_boot) != MAPPER_BOOT_END - MAPPER_BOOT_START:
            raise ValueError("Mapper boot code does not fill its fixed-bank reservation")
        image[HEADER_SIZE + MAPPER_BOOT_START:HEADER_SIZE + MAPPER_BOOT_END] = mapper_boot
        if len(video_services) != VIDEO_SERVICE_END - VIDEO_SERVICE_START:
            raise ValueError("Video services do not fill their mapper spans")
        for start, end in VIDEO_SERVICE_SPANS:
            image[HEADER_SIZE + start:HEADER_SIZE + end] = video_services[
                start - VIDEO_SERVICE_START:end - VIDEO_SERVICE_START
            ]
        image[HEADER_SIZE + VRAM_TABLE_START:HEADER_SIZE + VRAM_TABLE_END] = frame_vram_tables()
        title = compose(self.chr)
        if len(title) != TITLE_PRG_END - TITLE_PRG_START:
            raise ValueError("Title data does not fit the bank 0 layout")
        image[HEADER_SIZE + TITLE_PRG_START:HEADER_SIZE + TITLE_PRG_END] = title
        for start, end in ORIGINAL_CHR_SPANS:
            image[LEGACY_CHR_OFFSET + start:LEGACY_CHR_OFFSET + end] = self.chr[start:end]
        for first, stop in PLAYER_PALETTE_TILES:
            for tile in range(first, stop):
                index = tile * CHR_TILE_SIZE
                low = self.chr[index:index + 8]
                high = self.chr[index + 8:index + 16]
                remapped = high + bytes(a ^ b for a, b in zip(low, high))
                position = LEGACY_CHR_OFFSET + index
                image[position:position + CHR_TILE_SIZE] = remapped
        for tile, source in TEMPLATE_TILE_ALIASES:
            position = LEGACY_CHR_OFFSET + tile * CHR_TILE_SIZE
            index = source * CHR_TILE_SIZE
            image[position:position + CHR_TILE_SIZE] = self.chr[index:index + CHR_TILE_SIZE]
        for first, end, rows, first_part in MENU_SPRITE_TILES:
            pose = tiles(matrix(rows))
            start = LEGACY_CHR_OFFSET + first * CHR_TILE_SIZE
            size = (end - first) * CHR_TILE_SIZE
            offset = first_part * CHR_TILE_SIZE
            image[start:start + size] = pose[offset:offset + size]
        first, end = CREDIT_TILES
        image[LEGACY_CHR_OFFSET + first * CHR_TILE_SIZE:
              LEGACY_CHR_OFFSET + end * CHR_TILE_SIZE] = credit_glyphs(self.chr)
        start = LEGACY_CHR_OFFSET + TITLE_AMPERSAND * CHR_TILE_SIZE
        image[start:start + CHR_TILE_SIZE] = ampersand_glyph()
        return image


def unresolved_mapper_regions(*, generated_chr, replaced_prg=()):
    """Return the gaps left by the original input and the build sources."""
    expected_size = LEGACY_CHR_OFFSET + (0 if generated_chr else LEGACY_CHR_SIZE)
    local_spans = [(HEADER_SIZE + destination, HEADER_SIZE + destination + size)
                   for destination, _, size in SOURCE_PRG_SPANS]
    local_spans.extend((HEADER_SIZE + start, HEADER_SIZE + end)
                       for start, end in GENERATED_PRG_SPANS)
    local_spans.extend(replaced_prg)
    if not generated_chr:
        local_spans.extend((LEGACY_CHR_OFFSET + start, LEGACY_CHR_OFFSET + end)
                           for start, end in ORIGINAL_CHR_SPANS + DERIVED_CHR_SPANS)
    gaps = []
    cursor = HEADER_SIZE
    for start, end in sorted((*local_spans, (expected_size, expected_size))):
        if cursor < start:
            if cursor < LEGACY_CHR_OFFSET < start:
                gaps.extend(((cursor, LEGACY_CHR_OFFSET), (LEGACY_CHR_OFFSET, start)))
            else:
                gaps.append((cursor, start))
        cursor = max(cursor, end)
    return gaps


def inherit_unresolved_regions(image, inherited, *, generated_chr, gaps):
    """Populate only the mapper regions that still require the received input."""
    expected_size = LEGACY_CHR_OFFSET if generated_chr else len(image)
    if len(inherited) != expected_size or inherited[:HEADER_SIZE] != LEGACY_MAPPER_HEADER:
        raise ValueError("Mismatched intermediate mapper layout")
    inherited_prg = inherited_chr = 0
    for start, end in gaps:
        image[start:end] = inherited[start:end]
        if start < LEGACY_CHR_OFFSET:
            inherited_prg += end - start
        else:
            inherited_chr += end - start
    return inherited_prg, inherited_chr
