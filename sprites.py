"""Split a regular RGBA sheet and place every visible sprite on one baseline."""

from __future__ import annotations

import argparse
import json
from dataclasses import dataclass
from pathlib import Path

from PIL import Image, ImageDraw


def tiles(image, columns, rows):
    if min(columns, rows) < 1 or image.width % columns or image.height % rows:
        raise ValueError("sheet size must divide evenly into the grid")
    width, height = image.width // columns, image.height // rows
    for y in range(0, image.height, height):
        for x in range(0, image.width, width):
            yield image.crop((x, y, x + width, y + height)).convert("RGBA")


def trim(tile, cutoff=1):
    if not 1 <= cutoff <= 255:
        raise ValueError("alpha cutoff must be in 1..255")
    alpha = tile.getchannel("A")
    rect = alpha.point(lambda n: 255 if n >= cutoff else 0).getbbox()
    if rect is None:
        return None
    cropped = tile.crop(rect)
    cropped.putalpha(cropped.getchannel("A").point(lambda n: n if n >= cutoff else 0))
    return rect, cropped


def anchor(crop):
    row = crop.getchannel("A").crop((0, crop.height - 1, crop.width, crop.height))
    bounds = row.getbbox()
    if not bounds:
        raise ValueError("expected a trimmed sprite")
    return (bounds[0] + bounds[2] - 1) // 2, crop.height - 1


@dataclass(frozen=True)
class Canvas:
    width: int
    height: int
    pivot: tuple[int, int]


def layout(crops, padding=1):
    if padding < 0:
        raise ValueError("padding cannot be negative")
    sizes = [(anchor(im)[0], im.width, im.height) for im in crops if im is not None]
    if not sizes:
        raise ValueError("the whole sheet is transparent")
    left = max(x for x, _, _ in sizes)
    right = max(w - x for x, w, _ in sizes)
    height = max(h for _, _, h in sizes)
    return Canvas(left + right + padding * 2, height + padding * 2,
                  (left + padding, height - 1 + padding))


def place(crop, canvas):
    image = Image.new("RGBA", (canvas.width, canvas.height))
    if crop is not None:
        x, y = anchor(crop)
        image.paste(crop, (canvas.pivot[0] - x, canvas.pivot[1] - y))
    return image


def reduce_colors(frames, colors):
    if not 1 <= colors <= 256:
        raise ValueError("color count must be in 1..256")
    # One strip, one palette. Keep alpha out of the RGB distance calculation.
    points = bytearray()
    for frame in frames:
        rgba = frame.tobytes()
        for i in range(0, len(rgba), 4):
            if rgba[i + 3]:
                points.extend(rgba[i : i + 3])
    if not points:
        return [frame.copy() for frame in frames]
    strip = Image.frombytes("RGB", (len(points) // 3, 1), bytes(points))
    reduced = strip.quantize(colors=colors, dither=Image.Dither.NONE).convert("RGB")
    rgb = reduced.tobytes()
    position = 0
    out = []
    for frame in frames:
        pixels = bytearray(frame.tobytes())
        for i in range(0, len(pixels), 4):
            if pixels[i + 3]:
                pixels[i : i + 3] = rgb[position : position + 3]
                position += 3
        out.append(Image.frombytes("RGBA", frame.size, bytes(pixels)))
    return out


def prepare(image, columns, rows, padding=1, cutoff=1, colors=None):
    parts = [trim(tile, cutoff) for tile in tiles(image, columns, rows)]
    crops = [part[1] if part else None for part in parts]
    canvas = layout(crops, padding)
    w, h = canvas.width, canvas.height
    if w * h * columns * rows > 16_000_000:
        raise ValueError("output sheet is too large")
    frames = [place(crop, canvas) for crop in crops]
    if colors is not None:
        frames = reduce_colors(frames, colors)
    result = Image.new("RGBA", (w * columns, h * rows))
    rects = []
    for i, frame in enumerate(frames):
        x, y = (i % columns) * w, (i // columns) * h
        result.paste(frame, (x, y))
        rects.append({"index": i, "xywh": [x, y, w, h],
                      "source_box": list(parts[i][0]) if parts[i] else None})
    return result, {"cell": [w, h], "pivot": list(canvas.pivot), "frames": rects}


def demo():
    sheet = Image.new("RGBA", (80, 20))
    draw = ImageDraw.Draw(sheet)
    for i, (root, y) in enumerate(((7, 16), (9, 12), (11, 18), (8, 15))):
        x = i * 20 + root
        top = y - 4 - 2 * i
        draw.rectangle((x - 2, y - 2, x + 2, y), fill="#b7623c")
        draw.rectangle((x - 3, y - 3, x + 3, y - 2), fill="#eeaa69")
        draw.line((x, y - 4, x, top), fill="#28604c")
        for side in (1, -1):
            a = top - (1 if side == 1 else 0)
            draw.polygon([(x, a), (x + side * 4, a), (x + side * 5, a - 3),
                          (x + side * 2, a - 3)], fill="#439b63" if side == 1 else "#85bd54")
        if i == 3:
            draw.rectangle((x - 1, top - 5, x + 1, top - 3), fill="#ef6c68")
    return sheet


def comparison(before, after, manifest, columns, scale=8):
    width = max(before.width, after.width)
    result = Image.new("RGBA", (width + 4, before.height + after.height + 7), "#152337")
    left = 2 + (width - before.width) // 2
    aligned = 2 + (width - after.width) // 2
    result.alpha_composite(before, (left, 1))
    offset = before.height + 5
    result.alpha_composite(after, (aligned, offset))
    draw = ImageDraw.Draw(result)
    _, ch = manifest["cell"]
    for i, tile in enumerate(tiles(before, columns, after.height // ch)):
        rect = tile.getchannel("A").getbbox()
        if rect:
            x = i % columns * tile.width + left
            y = i // columns * tile.height + 1 + rect[3]
            draw.line((x + 1, y, x + tile.width - 2, y), fill="#d28363")
    for i in range(after.height // ch):
        y = offset + i * ch + manifest["pivot"][1] + 1
        draw.line((aligned, y, aligned + after.width - 1, y), fill="#68ceb7")
    return result.resize((result.width * scale, result.height * scale), Image.Resampling.NEAREST)


def save(folder, result, manifest, preview):
    folder.mkdir(parents=True, exist_ok=False)
    result.save(folder / "sheet.png")
    preview.save(folder / "compare.png")
    (folder / "frames.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf8"
    )


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true")
    source.add_argument("--sheet", type=Path)
    parser.add_argument("--cols", type=int, default=4)
    parser.add_argument("--rows", type=int, default=1)
    parser.add_argument("--colors", type=int)
    parser.add_argument("--cutoff", type=int, default=1)
    parser.add_argument("--pad", type=int, default=1)
    parser.add_argument("-o", "--out", required=True, type=Path)
    a = parser.parse_args(argv)
    try:
        if a.demo:
            image = demo()
        else:
            with Image.open(a.sheet) as im:
                if im.width * im.height > 4_000_000:
                    raise ValueError("expected a small sprite sheet")
                image = im.convert("RGBA")
        if min(a.rows, a.cols) < 1 or a.rows * a.cols > 4096:
            raise ValueError("expected 1 to 4096 cells")
        result, info = prepare(image, a.cols, a.rows, a.pad, a.cutoff, a.colors)
        scale = max(1, min(12, 1280 // max(image.width, result.width, image.height + result.height)))
        pixels = (max(image.width, result.width) + 4) * (image.height + result.height + 7)
        if pixels * scale**2 > 20_000_000:
            raise ValueError("preview would be too large")
        preview = comparison(image, result, info, a.cols, scale)
        save(a.out, result, info, preview)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(f"{len(info['frames'])} frames · {info['cell']} · pivot {info['pivot']}")


if __name__ == "__main__":
    main()
