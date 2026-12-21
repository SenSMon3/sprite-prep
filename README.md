# sprite-prep

All four seedlings sit in equally sized cells, but the pots bounce when you play the frames in sequence. The bottom row shows what happens after trimming transparent margins and aligning the bases.

![Four plant sprites before and after alignment](examples/compare.png)

Use Python 3.10 or newer and a fresh output directory for each run.

~~~sh
python -m pip install -r requirements.txt
python sprites.py --demo -o demo
python sprites.py --sheet examples/seedlings.png --cols 4 --rows 1 --colors 4 -o four
~~~

- `sheet.png` contains the aligned frames.
- `frames.json` records each crop and anchor relative to the top-left corner of the original cell.
- `compare.png` is an enlarged preview with guides.

Frames run left to right, then top to bottom. Empty cells keep their frame numbers. The anchor sits halfway between the outermost visible pixels on the lowest occupied row, rounded left.

If a faint shadow pulls a sprite off the baseline, try `--cutoff 96`. The palette set by `--colors` is shared across all frames. Alpha stays separate.

The input needs a regular grid. Rotated frames from a texture packer need unpacking first.

To run the tests, install pytest and run `python -m pytest -q`.
