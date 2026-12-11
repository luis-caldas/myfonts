import argparse
import math
from pathlib import Path

import pathops
from fontTools.ttLib import TTFont
from fontTools.pens.ttGlyphPen import TTGlyphPen


def patch_zero(font):
    if "glyf" not in font or "zero" not in font["glyf"]:
        return

    glyf_table = font["glyf"]
    glyph_set = font.getGlyphSet()

    original = pathops.Path()
    glyph_set["zero"].draw(original.getPen())

    # Identify the outer contour and inner counter
    contours = sorted(
        original.contours,
        key=lambda contour: abs(contour.area),
        reverse=True,
    )

    outer = contours[0]
    inner = contours[1]

    x_min, y_min, x_max, y_max = outer.bounds
    ix_min, iy_min, ix_max, iy_max = inner.bounds

    width = x_max - x_min
    height = y_max - y_min

    # Measure the original stroke weights
    vertical_weight = (
        (ix_min - x_min) + (x_max - ix_max)
    ) / 2

    horizontal_weight = (
        (iy_min - y_min) + (y_max - iy_max)
    ) / 2

    # Match the slash to the existing glyph stroke weight
    thickness = math.sqrt(
        vertical_weight * horizontal_weight
    )

    # Preserve the original steep slash angle
    dx = width * 0.68
    dy = height * 0.76
    length = math.hypot(dx, dy)

    ux = dx / length
    uy = dy / length

    nx = -uy * thickness / 2
    ny = ux * thickness / 2

    cx = (x_min + x_max) / 2
    cy = (y_min + y_max) / 2

    # Extend the slash beyond the glyph
    reach = math.hypot(width, height)

    x1 = cx - ux * reach
    y1 = cy - uy * reach
    x2 = cx + ux * reach
    y2 = cy + uy * reach

    slash = pathops.Path()
    slash.moveTo(x1 + nx, y1 + ny)
    slash.lineTo(x2 + nx, y2 + ny)
    slash.lineTo(x2 - nx, y2 - ny)
    slash.lineTo(x1 - nx, y1 - ny)
    slash.close()

    # Clip the slash to the original outer silhouette
    clipped = pathops.op(
        slash,
        outer,
        pathops.PathOp.INTERSECTION,
    )

    # Merge the outlines to eliminate overlapping contours
    merged = pathops.op(
        original,
        clipped,
        pathops.PathOp.UNION,
        fix_winding=True,
    )

    pen = TTGlyphPen(glyph_set)
    merged.draw(pen)
    glyf_table["zero"] = pen.glyph()


def patch_cmap(font, lowercase, normal_colon):
    for cmap in font["cmap"].tables:
        if not cmap.isUnicode() or not hasattr(cmap, "cmap"):
            continue

        # Map the ratio symbol to the standard colon
        if normal_colon and 0x003A in cmap.cmap:
            cmap.cmap[0x2236] = cmap.cmap[0x003A]

        # Render uppercase characters as lowercase
        if lowercase:
            for codepoint in list(cmap.cmap):
                char = chr(codepoint)
                lower = char.lower()

                if char.isupper() and len(lower) == 1:
                    if ord(lower) in cmap.cmap:
                        cmap.cmap[codepoint] = cmap.cmap[ord(lower)]


def patch_font(font_path, args):
    with TTFont(font_path) as font:
        if args.slashed_zero:
            patch_zero(font)

        patch_cmap(
            font,
            lowercase=args.lowercase,
            normal_colon=args.normal_colon,
        )

        font.save(font_path)


def main():
    parser = argparse.ArgumentParser()

    parser.add_argument("directory", type=Path)
    parser.add_argument("--lowercase", action="store_true")
    parser.add_argument("--slashed-zero", action="store_true")
    parser.add_argument("--normal-colon", action="store_true")

    args = parser.parse_args()

    fonts = sorted(args.directory.rglob("*.ttf"))

    if not fonts:
        parser.error("No TrueType fonts found")

    for font_path in fonts:
        print(f"Patching {font_path}")
        patch_font(font_path, args)


if __name__ == "__main__":
    main()

