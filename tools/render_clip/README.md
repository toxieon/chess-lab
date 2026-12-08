# render_clip

Small CLI to render **1080×1920** vertical chess clips from a PGN plus `commentary.json`. Frames are drawn with Pillow; video is encoded with the system **ffmpeg** binary (raw RGB pipe, H.264 yuv420p, faststart, **no audio**).

## Install

```bash
cd tools/render_clip
pip install -e ".[dev]"
```

System packages: **ffmpeg**, and **libcairo2** (for `cairosvg` SVG rasterization). Optional: **stockfish** on `PATH` for the eval bar.

## Usage

```bash
render_clip game.pgn commentary.json -o out.mp4 --post post.md --player Brandon
# or
python -m render_clip game.pgn commentary.json -o out.mp4
```

### `commentary.json`

JSON array of objects:

| Field   | Type | Description |
|--------|------|-------------|
| `ply`  | int  | 1-based half-move index (ply 1 = White’s first move). |
| `text` | str  | Caption shown for ~2.5s on that ply. |
| `tone` | str  | Optional: `hype`, `neutral`, `oops` (unknown → neutral). |

### Hook (`post.md`)

The opening hook is read from `--post` or `post.md` beside the PGN:

- A line `Hook: Your one-line hook`, or
- A `## Hook` section; the first non-empty line below the heading is used.

The hook is shown for **2 seconds** over the **starting position**.

### Board orientation

`--player` (default `Brandon`) is matched case-insensitively as a substring of the PGN `White` / `Black` headers. That player’s pieces are placed at the **bottom** of the board (board flips when they are Black). If no match, White is at the bottom and a warning is logged.

### Timing

| Segment | Duration |
|---------|----------|
| Hook (if present) | 2.0s |
| Normal ply | 0.6s |
| Commentary ply | 2.5s |
| End card | 3.0s |

## Examples

```bash
render_clip examples/sample.pgn examples/commentary.json \
  -o /tmp/sample.mp4 --post examples/post.md
```

## Tests

```bash
pytest
```

## Committed assets (source & licence)

| Asset | Path | Source | Licence |
|-------|------|--------|---------|
| Chess pieces (cburnett) | `render_clip/assets/pieces/*.svg` | [lichess-org/lila `public/piece/cburnett`](https://github.com/lichess-org/lila/tree/master/public/piece/cburnett) (Wikimedia / lichess set by Cburnett) | [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/) |
| DejaVu Sans Bold | `render_clip/assets/DejaVuSans-Bold.ttf` | [dejavu-fonts](https://dejavu-fonts.github.io/) | [Bitstream Vera / Arev licences](https://dejavu-fonts.github.io/License.html) (free use) |

When redistributing rendered videos that show the pieces, CC BY-SA 3.0 attribution for the cburnett set applies to those graphics.