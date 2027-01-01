"""The plan geometry of a fixed item's clear zone, and whether a point lies in a room. It loads no CAD."""
from .register import Dim


def _inside(pt, poly):
    x, y = pt
    hit = False
    for (x1, y1), (x2, y2) in zip(poly, poly[1:] + poly[:1]):
        if (y1 > y) != (y2 > y) and x < x1 + (y - y1) * (x2 - x1) / (y2 - y1):
            hit = not hit
    return hit


def face_width(f):
    """A fixed item's face on its clear_side: the width along the wall, with the basis and source of its size."""
    return Dim(f.d if f.clear_side in ("E", "W") else f.w, f.position.basis, f.position.source)


def confirmed_width(f, figure):
    """The width of a fixed item's zone that a result may rest on: a panel's face, or the authority's figure (a Dim,
    None while none is given) where that is wider. Any other item's zone is as wide as its face."""
    face = face_width(f)
    if f.clear_width is not None and figure is not None and figure.value > face.value:
        return figure
    return face


def stated_width(f, figure):
    """The width a fixed item's zone is drawn at. While the authority gives no figure, a panel's is its face or its
    row's clear_width_ft, the wider; once given, the figure replaces the row, so this is the confirmed width."""
    face = face_width(f)
    if figure is None and f.clear_width is not None and f.clear_width.value > face.value:
        return f.clear_width
    return confirmed_width(f, figure)


def zone_rect(f, width):
    """(x0, y0, x1, y1) of the clear zone in front of a fixed item, on its clear_side, clear_depth deep and `width`
    (confirmed_width or stated_width) wide, centred on the face (an assumption)."""
    x0, x1 = f.x - f.w / 2, f.x + f.w / 2
    y0, y1 = f.y - f.d / 2, f.y + f.d / 2
    if f.clear_side in ("E", "W"):
        y0, y1 = f.y - width.value / 2, f.y + width.value / 2
    else:
        x0, x1 = f.x - width.value / 2, f.x + width.value / 2
    d = f.clear_depth.value
    side = {"W": ((x0 - d, y0), (x0, y1)), "E": ((x1, y0), (x1 + d, y1)),
            "S": ((x0, y0 - d), (x1, y0)), "N": ((x0, y1), (x1, y1 + d))}[f.clear_side]
    return (side[0][0], side[0][1], side[1][0], side[1][1])
