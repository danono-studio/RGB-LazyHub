"""Pictures of light: the bar that shows the current effect and the small samples on the buttons.

Tk cannot draw soft edges or glow, so these are made here as image data, without an image library.
"""
import colorsys
import math
import struct
import zlib

from effects import DEFAULT_FX, compute_colors

SAMPLE_COLORS = {"color1": "#4f7dff", "color2": "#ff4f9a"}
BAR_LEDS = 96
CORE, GLOW = 0.17, 0.42  # half height of the bar itself, and strength of the glow next to it
FADE = 14  # pixels at both ends


def _png(width, height, rgba):
    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))
    rows = b"".join(b"\0" + rgba[y * width * 4:(y + 1) * width * 4] for y in range(height))
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(rows)) + chunk(b"IEND", b""))


def pill(colors, width, height):
    """PNG of a strip with round ends that shows the colors from left to right."""
    r, out = height / 2, bytearray()
    for y in range(height):
        for x in range(width):
            px, py = x + 0.5, y + 0.5
            distance = math.hypot(px - min(max(px, r), width - r), py - r)
            out += bytes((*colors[x * len(colors) // width], round(255 * max(0, min(1, r - distance + 0.5)))))
    return _png(width, height, bytes(out))


def sample(settings, width, height):
    """PNG that shows what an effect looks like, at a moment when it shows well; many start dark."""
    fx = {**DEFAULT_FX, **SAMPLE_COLORS, **settings, "brightness": 100}
    if fx["effect"] == "off":
        return pill([(128, 128, 136)], width, height)
    moments = (compute_colors(fx, 24, i * 0.37, seed=3) for i in range(40))
    return pill(max(moments, key=lambda colors: sum(map(sum, colors))), width, height)


def switch(on, track, knob, width, height):
    """PNG of a switch: a round knob inside a strip."""
    radius, gap, out = height / 2, height * 0.13, bytearray()
    middle = width - radius if on else radius
    for y in range(height):
        for x in range(width):
            px, py = x + 0.5, y + 0.5 - radius
            inside = max(0, min(1, radius - math.hypot(px - min(max(px, radius), width - radius), py) + 0.5))
            k = max(0, min(1, radius - gap - math.hypot(px - middle, py) + 0.5))
            out += bytes((*(round(a + (b - a) * k) for a, b in zip(track, knob)), round(255 * inside)))
    return _png(width, height, bytes(out))


def ring(size):
    """PNG of the color wheel ring in the logo."""
    middle, out = size / 2, bytearray()
    outer, inner = middle - 0.5, middle * 0.66
    for y in range(size):
        for x in range(size):
            dx, dy = x + 0.5 - middle, y + 0.5 - middle
            d = math.hypot(dx, dy)
            color = colorsys.hsv_to_rgb(math.atan2(dy, dx) / math.tau % 1, 0.78, 1)
            out += bytes((*(round(c * 255) for c in color), round(255 * max(0, min(1, outer - d + 0.5, d - inner + 0.5)))))
    return _png(size, size, bytes(out))


def bar(colors, width, height, background, track):
    """PPM of a glowing light bar. LEDs that are off show the track, not black."""
    def row_of(unlit):
        blended = []
        for c in colors:
            dark = 1 - max(c) / 255
            blended.append(bytes(min(255, round(v + u * dark)) for v, u in zip(c, unlit)))
        row, steps = bytearray(), width / (len(colors) - 1)
        for x in range(width):  # blend neighbors, like the diffuser of a real strip
            i, part = divmod(x / steps, 1)
            left, right = blended[int(i)], blended[min(int(i) + 1, len(colors) - 1)]
            row += bytes(int(a + (b - a) * part) for a, b in zip(left, right))
        for x in range(min(FADE, width // 2)):
            k = ((x + 0.5) / FADE) ** 1.5
            for at in (x, width - 1 - x):
                for i in range(3):
                    row[at * 3 + i] = round(background[i] + (row[at * 3 + i] - background[i]) * k)
        return bytes(row)

    core, glow, half = row_of(track), row_of(background), []
    channels = [glow[i::3] for i in range(3)]
    for y in range((height + 1) // 2):
        d = abs(y + 0.5 - height / 2) / height  # 0 in the middle, 0.5 at the edge
        if d <= CORE:
            half.append(core)
            continue
        k = GLOW * ((0.5 - d) / (0.5 - CORE)) ** 2
        line = bytearray(width * 3)
        for i, channel in enumerate(channels):
            line[i::3] = channel.translate(bytes(round(background[i] + (v - background[i]) * k) for v in range(256)))
        half.append(bytes(line))
    return b"P6 %d %d 255\n" % (width, height) + b"".join(half + half[:height // 2][::-1])
