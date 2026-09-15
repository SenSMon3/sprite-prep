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
