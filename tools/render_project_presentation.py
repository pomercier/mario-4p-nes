#!/usr/bin/env python3
"""Render the original arcade illustrations and the README's cadence chart."""
import csv
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
MEDIA = ROOT / "docs" / "media"
WIDTH = 1200
NIGHT = "#10132b"
PANEL = "#1a2145"
EDGE = "#3b4a76"
INK = "#fff1ce"
MUTED = "#bac9e8"
GOLD = "#ffcd57"
SKY = "#72ddff"
PLAYER_COLORS = ["#ff7069", "#83df86", SKY, "#ff9ac5"]
FONT = "DejaVuSansMono.ttf"
BOLD = "DejaVuSansMono-Bold.ttf"

# Seven-row letterforms for the title and digits on the controller cartridges.
GLYPHS = {
    "M": ("10001", "11011", "10101", "10001", "10001", "10001", "10001"),
    "A": ("01110", "11011", "10001", "11111", "10001", "10001", "10001"),
    "R": ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    "I": ("11111", "00100", "00100", "00100", "00100", "00100", "11111"),
    "O": ("01110", "11011", "10001", "10001", "10001", "11011", "01110"),
    "4": ("10010", "10010", "10010", "11111", "00010", "00010", "00010"),
    "P": ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
}


def letter(draw, text, x, y, size, color):
    for index, char in enumerate(text):
        for row, pixels in enumerate(GLYPHS.get(char, ())):
            for column, pixel in enumerate(pixels):
                if pixel == "1":
                    dx = x + (index * 6 + column) * size
                    dy = y + row * size
                    draw.rectangle((dx, dy, dx + size - 1, dy + size - 1), fill=color)


def label(draw, text, x, y, size=23, color=INK, bold=False, anchor="lt"):
    draw.text((x, y), text, fill=color, anchor=anchor,
              font=ImageFont.truetype(BOLD if bold else FONT, size))


def canvas(height):
    image = Image.new("RGB", (WIDTH, height), NIGHT)
    draw = ImageDraw.Draw(image)
    for y in range(18, height, 24):
        for x in range(18, WIDTH, 24):
            draw.point((x, y), fill=EDGE)
    return image, draw


def panel(draw, box, border=EDGE, fill=PANEL):
    x, y, right, bottom = box
    draw.rectangle((x + 6, y + 7, right + 6, bottom + 7), fill="#080b19")
    draw.rectangle(box, outline=border, fill=fill, width=2)
    for cx, cy in [(x, y), (right - 7, y), (x, bottom - 7), (right - 7, bottom - 7)]:
        draw.rectangle((cx, cy, cx + 7, cy + 7), fill=border)


def diamond(draw, x, y, width, color):
    draw.polygon([(x, y - width), (x + width, y), (x, y + width), (x - width, y)], fill=color)


def controller(draw, x, y, color):
    draw.rectangle((x + 5, y + 6, x + 96, y + 58), fill="#050820")
    draw.rectangle((x, y, x + 92, y + 53), fill=INK)
    draw.rectangle((x + 4, y + 4, x + 88, y + 49), fill=NIGHT)
    draw.rectangle((x + 24, y + 13, x + 30, y + 39), fill=MUTED)
    draw.rectangle((x + 14, y + 23, x + 40, y + 29), fill=MUTED)
    diamond(draw, x + 60, y + 31, 6, color)
    diamond(draw, x + 76, y + 22, 6, color)
    draw.rectangle((x + 42, y + 7, x + 53, y + 10), fill=color)


def hero(version):
    image, draw = canvas(410)
    draw.rectangle((20, 20, 1179, 388), outline=EDGE, width=2)
    draw.line((42, 86, 1158, 86), fill=EDGE, width=2)
    label(draw, "NES   /   FOUR SCORE", 49, 49, color=SKY, bold=True)
    label(draw, f"{version}  •  NTSC", 1150, 49, color=GOLD, bold=True, anchor="rt")
    for x, y in [(740, 133), (977, 120), (1104, 156), (718, 259), (1083, 277)]:
        diamond(draw, x, y, 5, SKY)
    label(draw, "CO-OP ENGINE", 52, 115, 20, MUTED, bold=True)
    letter(draw, "MARIO 4P", 54, 161, 12, "#633b67")
    letter(draw, "MARIO 4P", 48, 153, 12, GOLD)
    label(draw, "FOUR CONTROLLERS. ONE PHYSICS ENGINE.", 50, 268, 21, INK)
    draw.polygon([(822, 115), (952, 115), (970, 133), (970, 268),
                  (806, 268), (806, 133)], fill="#6480a8")
    draw.rectangle((820, 138, 956, 240), fill=NIGHT)
    for i, color in enumerate(PLAYER_COLORS):
        draw.rectangle((829 + i * 30, 150, 851 + i * 30, 229), fill=color)
    letter(draw, "4P", 853, 164, 6, NIGHT)
    for x, y, color in [(750, 110, PLAYER_COLORS[0]), (990, 117, PLAYER_COLORS[1]),
                        (735, 219, PLAYER_COLORS[2]), (1007, 219, PLAYER_COLORS[3])]:
        controller(draw, x, y, color)
    for i, (tag, color) in enumerate(zip(("P1 MARIO", "P2 LUIGI", "P3 TOAD", "P4 PEACH"), PLAYER_COLORS)):
        x = 49 + i * 280
        panel(draw, (x, 319, x + 253, 366), color)
        label(draw, tag, x + 126, 331, 22, color, bold=True, anchor="mt")
    image.save(MEDIA / "arcade.png", optimize=True)


def timeline(version):
    image, draw = canvas(640)
    label(draw, "CHECKPOINTS", 38, 30, 38, GOLD, bold=True)
    label(draw, "THE VERSION TIMELINE", 1160, 43, 20, MUTED, anchor="rt")
    items = [
        ("V12 → V19", "FOUR-PLAYER CO-OP", ("Player order, counters", "and independent shots")),
        ("V21 → V28", "BUSY SCENES", ("Collisions, sprites", "and projectiles")),
        ("V31 → V37", "SHARED ENGINE", ("Eliminations, platforms", "and transformations")),
        ("V39 → V41", "DRAW AND RESET", ("Resets, springs", "and graphics")),
        ("V44 → V45", "TRANSITIONS", ("Four-player benchmark", "and pipe exits")),
        (f"V47 → {version}", "FRAME TIMING", ("Resident actor state,", "enemy and sprite passes")),
    ]
    coords = [(39, 152), (423, 152), (807, 152), (807, 365), (423, 365), (39, 365)]
    centers = [(x + 175, y - 26) for x, y in coords]
    draw.line(centers, fill=SKY, width=4)
    for index, ((version, name, lines), (x, y), (cx, cy)) in enumerate(zip(items, coords, centers)):
        color = GOLD if index == len(items) - 1 else PLAYER_COLORS[index % 4]
        diamond(draw, cx, cy, 12, color)
        panel(draw, (x, y, x + 349, y + 155), color)
        label(draw, version, x + 16, y + 15, 20, color, bold=True)
        label(draw, name, x + 16, y + 51, 25, INK, bold=True)
        for offset, line in enumerate(lines):
            label(draw, line, x + 16, y + 91 + offset * 25, 19, MUTED)
    draw.line((39, 555, 1156, 555), fill=EDGE, width=2)
    label(draw, "NEXT CHECKPOINT", 40, 590, 21, GOLD, bold=True)
    label(draw, "Shared collision and projectile work", 1160, 591, 20, MUTED, anchor="rt")
    image.save(MEDIA / "timeline.png", optimize=True)


def cadence(rows, streaks):
    image, draw = canvas(680)
    label(draw, "FRAME TIMING IN NTSC EMULATION", 45, 34, 34, GOLD, bold=True)
    label(draw, f"{rows[-1]['scenes']} scenes  /  missed updates", 46, 83, 22, MUTED)
    chart = (120, 135, 1135, 359)
    left, top, right, bottom = chart
    panel(draw, chart)
    values = [int(row["missed_updates"]) for row in rows]
    span = max(values) - min(values)
    step = 500 if span > 1600 else 250 if span > 800 else 100
    low = min(values) // step * step
    high = (max(values) + step - 1) // step * step
    for tick in range(low, high + 1, step):
        y = round(bottom - 15 - (tick - low) * (bottom - top - 28) / (high - low))
        draw.line((left + 2, y, right - 2, y), fill=EDGE)
        label(draw, str(tick), left - 10, y, 17, MUTED, anchor="rm")
    points = [
        (left + round((i + 0.5) * (right - left) / len(rows)),
         round(bottom - 15 - (v - low) * (bottom - top - 28) / (high - low)))
        for i, v in enumerate(values)
    ]
    draw.line(points, fill=SKY, width=4)
    value_size = min(18, max(12, int((right - left) / (3.5 * len(rows)))))
    version_size = min(20, max(12, int((right - left) / (2.8 * len(rows)))))
    for i, ((x, y), row, value) in enumerate(zip(points, rows, values)):
        color = GOLD if i == len(rows) - 1 else SKY
        diamond(draw, x, y, 8, color)
        label(draw, f"{value:,}", x, y - 31, value_size, INK, bold=True, anchor="mt")
        label(draw, row["version"], x, 375, version_size, color, bold=True, anchor="mt")
    label(draw, "LONGEST STREAK IN THE MAIN SET", 47, 428, 23, GOLD, bold=True)
    label(draw, "Measured versions", 1135, 432, 17, MUTED, anchor="rt")
    panel(draw, (left, 469, right, 624))
    streak_points = [(x, 606 - round(114 * streaks[row["version"]] / 200), streaks[row["version"]])
                     for (x, _), row in zip(points, rows) if row["version"] in streaks]
    for value in (0, 100, 200):
        y = 606 - round(114 * value / 200)
        draw.line((left + 2, y, right - 2, y), fill=EDGE)
        label(draw, str(value), left - 10, y, 17, MUTED, anchor="rm")
    draw.line([(x, y) for x, y, _ in streak_points], fill=PLAYER_COLORS[3], width=4)
    for x, y, value in streak_points:
        diamond(draw, x, y, 7, PLAYER_COLORS[3])
        label(draw, str(value), x, y + 14 if value > 160 else y - 27, 18, INK, bold=True, anchor="mt")
    label(draw, "Total misses use a zoomed scale. Streaks measure the single longest slowdown.", 47, 651, 18, MUTED)
    image.save(MEDIA / "cadence.png", optimize=True)


def engine():
    image, draw = canvas(480)
    label(draw, "INSIDE ONE NTSC FRAME", 39, 32, 36, GOLD, bold=True)
    nodes = [
        (40, 113, "FOUR SCORE", "Serial input", SKY),
        (424, 113, "CPU / 6502", "Four player contexts", GOLD),
        (808, 113, "SHARED WORLD", "Enemies, terrain, collision", PLAYER_COLORS[1]),
        (40, 302, "FRAME OUTPUT", "PPU rendering + APU audio", SKY),
        (424, 302, "GRAPHICS", "OAM order + CHR banks", PLAYER_COLORS[3]),
        (808, 302, "ACTOR RESULTS", "Positions, forms, awards", PLAYER_COLORS[0]),
    ]
    draw.line([(371, 175), (424, 175)], fill=SKY, width=4)
    draw.line([(755, 175), (808, 175)], fill=SKY, width=4)
    draw.line([(974, 232), (974, 302)], fill=SKY, width=4)
    draw.line([(808, 366), (755, 366)], fill=SKY, width=4)
    draw.line([(424, 366), (371, 366)], fill=SKY, width=4)
    for x, y, name, detail, color in nodes:
        panel(draw, (x, y, x + 331, y + 120), color)
        label(draw, name, x + 18, y + 23, 25, color, bold=True)
        label(draw, detail, x + 18, y + 67, 18, INK)
    for x, y, heading in [(410, 175, 1), (794, 175, 1), (766, 366, -1), (382, 366, -1)]:
        draw.polygon([(x, y), (x - heading * 11, y - 7), (x - heading * 11, y + 7)], fill=SKY)
    draw.polygon([(974, 290), (967, 279), (981, 279)], fill=SKY)
    label(draw, "INPUT → SIMULATION → VIDEO AND AUDIO", 39, 449, 18, MUTED)
    image.save(MEDIA / "engine.png", optimize=True)


def projectile_flow():
    frames = []
    for step in range(4):
        image, draw = canvas(400)
        label(draw, "EIGHT INDEPENDENT FIREBALL SLOTS", 40, 33, 34, GOLD, bold=True)
        label(draw, "V54  /  PROJECTILE UPDATE", 41, 85, 19, MUTED)
        stages = [
            ("1  INPUT", "Two slots per player"),
            ("2  MOTION", "Position and bounce"),
            ("3  BOX SCAN", "Shared enemies"),
            ("4  OUTPUT", "Native hit and draw"),
        ]
        for i, (name, description) in enumerate(stages):
            x = 41 + 287 * i
            color = GOLD if i == step else EDGE
            panel(draw, (x, 133, x + 255, 226), color)
            label(draw, name, x + 15, 149, 22, color if i == step else SKY, bold=True)
            label(draw, description, x + 15, 187, 17)
            if i < len(stages) - 1:
                draw.line((x + 256, 180, x + 284, 180), fill=SKY, width=3)
        for i, (name, color) in enumerate(zip(("MARIO", "LUIGI", "TOAD", "PEACH"), PLAYER_COLORS)):
            x = 41 + 287 * i
            panel(draw, (x, 279, x + 255, 342), color)
            label(draw, name, x + 15, 300, 20, color, bold=True)
            for slot in range(2):
                cx = x + 186 + slot * 38
                diamond(draw, cx, 310, 10, color if step in (1, 2) else MUTED)
        label(draw, "MARIO / LUIGI  ·  NES RAM", 45, 362, 17, MUTED)
        label(draw, "TOAD / PEACH  ·  CARTRIDGE RAM", 620, 362, 17, MUTED)
        frames.append(image)
    frames[0].save(MEDIA / "projectile-flow.gif", save_all=True, append_images=frames[1:],
                   duration=[1100, 1100, 1100, 1700], loop=0, optimize=True)


if __name__ == "__main__":
    MEDIA.mkdir(parents=True, exist_ok=True)
    with (ROOT / "docs" / "frame-timing.csv").open(newline="") as data:
        timing = list(csv.DictReader(data))
    with (ROOT / "docs" / "frame-streak.csv").open(newline="") as data:
        streaks = {row["version"]: int(row["longest_streak"]) for row in csv.DictReader(data)}
    version = timing[-1]["version"]
    hero(version)
    timeline(version)
    cadence(timing, streaks)
    engine()
    projectile_flow()
