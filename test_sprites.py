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


def test_pivot():
    source = s.demo()
    sheet, info = s.prepare(source, 4, 1)
    for old, new in zip(s.tiles(source, 4, 1), s.tiles(sheet, 4, 1), strict=True):
        rect, crop = s.trim(new)
        x, y = s.anchor(crop)
        assert [x + rect[0], y + rect[1]] == info["pivot"]
        assert s.trim(old)[1].tobytes() == crop.tobytes()


def test_asymmetric():
    tile = Image.new("RGBA", (18, 4))
    for x, y in [(0, 0), (8, 3), (9, 3), (17, 0)]:
        tile.putpixel((x, y), (12, 34, 56, 128))
    output, info = s.prepare(tile, 2, 1, padding=0)
    assert info["cell"] == [17, 4]
    assert info["pivot"] == [8, 3]
    assert output.getchannel("A").histogram()[128] == 4
