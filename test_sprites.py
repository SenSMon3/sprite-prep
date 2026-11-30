import json

from PIL import Image
import pytest
import sprites as s


def test_grid():
    image = Image.new("L", (2, 2))
    image.putdata([1, 2, 3, 4])
    assert [tile.getpixel((0, 0))[0] for tile in s.tiles(image, 2, 2)] == [1, 2, 3, 4]
    with pytest.raises(ValueError):
        list(s.tiles(image, 3, 1))
