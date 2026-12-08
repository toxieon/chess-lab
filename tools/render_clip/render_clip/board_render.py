"""Render chess frames with Pillow."""

from __future__ import annotations

import io
import textwrap
from dataclasses import dataclass
from pathlib import Path

import cairosvg
import chess
from PIL import Image, ImageDraw, ImageFont

from render_clip.commentary import CommentaryEntry
from render_clip.ffmpeg_encode import HEIGHT, WIDTH

ASSETS = Path(__file__).resolve().parent / "assets"
PIECES_DIR = ASSETS / "pieces"
FONT_PATH = ASSETS / "DejaVuSans-Bold.ttf"

LIGHT_SQ = (240, 217, 181)
DARK_SQ = (181, 136, 99)
BOARD_MARGIN_X = 48
TOP_SAFE = 200
BOTTOM_SAFE = 120
BAR_WIDTH = 36
BAR_GAP = 24
HIGHLIGHT_FROM = (155, 199, 90, 200)
HIGHLIGHT_TO = (130, 181, 74, 210)
LAST_MOVE = (255, 255, 80, 160)

TONE_CAPTION_BG = {
    "neutral": (28, 32, 48, 230),
    "hype": (48, 28, 72, 230),
    "oops": (72, 32, 28, 230),
}


@dataclass(frozen=True)
class PlyState:
    board: chess.Board
    last_move: chess.Move | None


def _piece_key(piece: chess.Piece) -> str:
    colour = "w" if piece.color == chess.WHITE else "b"
    kind = piece.symbol().upper()
    return f"{colour}{kind}"


class AssetCache:
    def __init__(self, piece_px: int):
        self.piece_px = piece_px
        self._pieces: dict[str, Image.Image] = {}
        self._font_lg = ImageFont.truetype(str(FONT_PATH), 52)
        self._font_md = ImageFont.truetype(str(FONT_PATH), 40)
        self._font_sm = ImageFont.truetype(str(FONT_PATH), 32)

    def piece_image(self, piece: chess.Piece) -> Image.Image:
        key = _piece_key(piece)
        if key not in self._pieces:
            svg_path = PIECES_DIR / f"{key}.svg"
            png = cairosvg.svg2png(
                url=str(svg_path),
                output_width=self.piece_px,
                output_height=self.piece_px,
            )
            self._pieces[key] = Image.open(io.BytesIO(png)).convert("RGBA")
        return self._pieces[key]

    @property
    def font_lg(self) -> ImageFont.FreeTypeFont:
        return self._font_lg

    @property
    def font_md(self) -> ImageFont.FreeTypeFont:
        return self._font_md

    @property
    def font_sm(self) -> ImageFont.FreeTypeFont:
        return self._font_sm


def _layout_board(flip: bool, show_eval: bool = True) -> tuple[int, int, int]:
    usable_w = WIDTH - 2 * BOARD_MARGIN_X
    max_h = HEIGHT - TOP_SAFE - BOTTOM_SAFE
    board_outer = min(usable_w - BAR_WIDTH - BAR_GAP, max_h)
    board_outer = board_outer // 8 * 8
    sq = board_outer // 8
    if show_eval:
        total_w = board_outer + BAR_GAP + BAR_WIDTH
    else:
        total_w = board_outer
    start_x = (WIDTH - total_w) // 2
    start_y = TOP_SAFE + (max_h - board_outer) // 2
    return start_x, start_y, sq


def _square_xy(
    file: int,
    rank: int,
    *,
    start_x: int,
    start_y: int,
    sq: int,
    flip: bool,
) -> tuple[int, int]:
    if flip:
        file = 7 - file
        rank = 7 - rank
    return start_x + file * sq, start_y + (7 - rank) * sq


def _draw_board(
    draw: ImageDraw.ImageDraw,
    board: chess.Board,
    *,
    start_x: int,
    start_y: int,
    sq: int,
    flip: bool,
    last_move: chess.Move | None,
    base: Image.Image,
    cache: AssetCache,
) -> None:
    for rank in range(8):
        for file in range(8):
            square = chess.square(file, rank)
            x, y = _square_xy(
                file, rank, start_x=start_x, start_y=start_y, sq=sq, flip=flip
            )
            is_light = (file + rank) % 2 == 1  # a1 (file 0, rank 0) is dark
            fill = LIGHT_SQ if is_light else DARK_SQ
            draw.rectangle([x, y, x + sq - 1, y + sq - 1], fill=fill)

    if last_move is not None:
        overlay = Image.new("RGBA", base.size, (0, 0, 0, 0))
        odraw = ImageDraw.Draw(overlay)
        for sq_idx in (last_move.from_square, last_move.to_square):
            file = chess.square_file(sq_idx)
            rank = chess.square_rank(sq_idx)
            x, y = _square_xy(
                file, rank, start_x=start_x, start_y=start_y, sq=sq, flip=flip
            )
            odraw.rectangle([x, y, x + sq - 1, y + sq - 1], fill=LAST_MOVE)
        base.alpha_composite(overlay)

    for square in chess.SQUARES:
        piece = board.piece_at(square)
        if piece is None:
            continue
        file = chess.square_file(square)
        rank = chess.square_rank(square)
        x, y = _square_xy(
            file, rank, start_x=start_x, start_y=start_y, sq=sq, flip=flip
        )
        img = cache.piece_image(piece)
        pad = sq // 12
        piece_size = sq - 2 * pad
        if img.size[0] != piece_size:
            img = img.resize((piece_size, piece_size), Image.Resampling.LANCZOS)
        base.alpha_composite(img, (x + pad, y + pad))


def _draw_eval_bar(
    draw: ImageDraw.ImageDraw,
    *,
    start_x: int,
    start_y: int,
    sq: int,
    white_cp: int | None,
) -> None:
    if white_cp is None:
        return
    board_outer = sq * 8
    bar_x = start_x + board_outer + BAR_GAP
    bar_top = start_y
    bar_bottom = start_y + board_outer
    draw.rounded_rectangle(
        [bar_x, bar_top, bar_x + BAR_WIDTH, bar_bottom],
        radius=8,
        fill=(40, 44, 52),
    )

    # White's share grows from the bottom (White's side of the bar).
    t = max(-1.0, min(1.0, white_cp / 800.0))
    inner_top = bar_top + 4
    inner_bottom = bar_bottom - 4
    white_share = (t + 1.0) / 2.0
    split = inner_bottom - int(round((inner_bottom - inner_top) * white_share))
    split = max(inner_top, min(inner_bottom, split))
    if split > inner_top:
        draw.rectangle(
            [bar_x + 4, inner_top, bar_x + BAR_WIDTH - 4, split],
            fill=(30, 30, 30),
        )
    if inner_bottom > split:
        draw.rectangle(
            [bar_x + 4, split, bar_x + BAR_WIDTH - 4, inner_bottom],
            fill=(245, 245, 245),
        )


def _wrap_text(text: str, width: int = 28) -> list[str]:
    return textwrap.wrap(text, width=width, break_long_words=False, break_on_hyphens=True)


def _draw_top_banner(
    base: Image.Image,
    text: str,
    *,
    tone: str,
    cache: AssetCache,
    subtitle: str | None = None,
) -> None:
    overlay = Image.new("RGBA", base.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    margin_x = 56
    top = 48
    max_w = WIDTH - 2 * margin_x
    lines = _wrap_text(text, width=26)
    if subtitle:
        lines = lines + [""] + _wrap_text(subtitle, width=30)

    line_heights = []
    for line in lines:
        if not line:
            line_heights.append(12)
            continue
        bbox = draw.textbbox((0, 0), line, font=cache.font_md)
        line_heights.append(bbox[3] - bbox[1] + 8)

    box_h = sum(line_heights) + 48
    bg = TONE_CAPTION_BG.get(tone, TONE_CAPTION_BG["neutral"])
    draw.rounded_rectangle(
        [margin_x - 16, top, WIDTH - margin_x + 16, top + box_h],
        radius=20,
        fill=bg,
    )

    y = top + 24
    for line, lh in zip(lines, line_heights, strict=False):
        if not line:
            y += lh
            continue
        font = cache.font_lg if len(lines) <= 2 and not subtitle else cache.font_md
        bbox = draw.textbbox((0, 0), line, font=font)
        tw = bbox[2] - bbox[0]
        x = (WIDTH - tw) // 2
        draw.text((x, y), line, fill=(255, 255, 255), font=font)
        y += lh

    base.alpha_composite(overlay)


def _draw_end_card(
    base: Image.Image,
    headline: str,
    result: str,
    cache: AssetCache,
) -> None:
    overlay = Image.new("RGBA", base.size, (0, 0, 0, 0))
    odraw = ImageDraw.Draw(overlay)
    odraw.rectangle([0, 0, WIDTH, HEIGHT], fill=(0, 0, 0, 140))
    base.alpha_composite(overlay)
    draw = ImageDraw.Draw(base)
    hb = draw.textbbox((0, 0), headline, font=cache.font_lg)
    rb = draw.textbbox((0, 0), result, font=cache.font_md)
    hw = hb[2] - hb[0]
    rw = rb[2] - rb[0]
    cy = HEIGHT // 2
    draw.text(((WIDTH - hw) // 2, cy - 60), headline, fill=(255, 255, 255), font=cache.font_lg)
    draw.text(((WIDTH - rw) // 2, cy + 20), result, fill=(220, 220, 220), font=cache.font_md)


def render_frame(
    state: PlyState,
    *,
    flip: bool,
    white_cp: int | None,
    caption: CommentaryEntry | None,
    hook_text: str | None,
    end_card: tuple[str, str] | None,
    cache: AssetCache,
    show_eval: bool = True,
) -> Image.Image:
    base = Image.new("RGBA", (WIDTH, HEIGHT), (18, 20, 28, 255))
    draw = ImageDraw.Draw(base)
    start_x, start_y, sq = _layout_board(flip, show_eval=show_eval)

    _draw_board(
        draw,
        state.board,
        start_x=start_x,
        start_y=start_y,
        sq=sq,
        flip=flip,
        last_move=state.last_move,
        base=base,
        cache=cache,
    )
    _draw_eval_bar(
        draw,
        start_x=start_x,
        start_y=start_y,
        sq=sq,
        white_cp=white_cp,
    )

    if hook_text:
        _draw_top_banner(base, hook_text, tone="hype", cache=cache)
    elif caption:
        _draw_top_banner(base, caption.text, tone=caption.tone, cache=cache)

    if end_card is not None:
        _draw_end_card(base, end_card[0], end_card[1], cache)

    return base.convert("RGB")


def build_ply_states(game: chess.pgn.Game) -> list[PlyState]:
    board = game.board()
    states: list[PlyState] = []
    last: chess.Move | None = None
    for move in game.mainline_moves():
        last = move
        board.push(move)
        states.append(PlyState(board=board.copy(stack=False), last_move=move))
    return states