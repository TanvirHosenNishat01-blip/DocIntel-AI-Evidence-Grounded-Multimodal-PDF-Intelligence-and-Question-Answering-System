"""Render page regions so vector figures retain their labels and geometry."""

import pymupdf

from app.ingestion.book_layout import FIGURE_WINDOWS
from app.schemas import FigureContent


def render_figure(page, number, caption, dpi, run_id):
    expected_page, top = FIGURE_WINDOWS[number]
    if page.number + 1 != expected_page:
        raise ValueError(f"Figure {number} appeared on unexpected page {page.number + 1}")
    # The printed caption bounds the graphic from below. It is part of the
    # image for reviewer context and also retained verbatim in the record.
    clip = pymupdf.Rect(0, top, page.rect.width, caption.bbox.y1 + 3)
    pixels = page.get_pixmap(clip=clip, dpi=dpi, alpha=False)
    content = FigureContent(
        image_path=f"figures/phase01/{run_id}/figure-{number}.png",
        dpi=dpi, width=pixels.width, height=pixels.height,
    )
    return content, clip, pixels.tobytes("png")
