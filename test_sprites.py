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


def test_empty_tile():
    im = Image.new("RGBA", (3, 1))
    im.putpixel((2, 0), (0, 0, 255, 255))
    _, info = s.prepare(im, 3, 1)
    assert [c["source_box"] for c in info["frames"]] == [None, None, [0, 0, 1, 1]]
    with pytest.raises(ValueError, match="transparent"):
        s.prepare(Image.new("RGBA", (4, 1)), 4, 1)


def test_cutoff():
    sprite = Image.new("RGBA", (3, 1))
    sprite.putdata([(1, 2, 3, a) for a in (14, 15, 16)])
    assert s.trim(sprite, 15)[0] == (1, 0, 3, 1)
    with pytest.raises(ValueError):
        s.trim(sprite, 0)


def test_shared_palette():
    src = s.demo()
    src.putpixel((7, 16), (12, 34, 56, 120))
    original, _ = s.prepare(src, 4, 1)
    reduced, _ = s.prepare(src, 4, 1, colors=3)
    assert original.getchannel("A").tobytes() == reduced.getchannel("A").tobytes()
    assert len({color[:3] for _, color in reduced.getcolors() if color[3]}) <= 3
    with pytest.raises(ValueError):
        s.prepare(src, 4, 1, colors=0)


def test_demo_cli(tmp_path):
    output = tmp_path / "sprites"
    args = ["--demo", "-o", str(output)]
    s.main(args)
    payload = json.loads((output / "frames.json").read_text())
    with Image.open(output / "sheet.png") as f:
        assert f.size == (payload["cell"][0] * 4, payload["cell"][1])
    with pytest.raises(SystemExit):
        s.main(args)
