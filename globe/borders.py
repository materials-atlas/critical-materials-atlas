"""
Atlas globe - borders as the globe draws them.

Natural Earth's default country file follows de facto control: it draws Crimea as part of Russia. The globe
does not. It follows the United Nations General Assembly, resolution 68/262 of 27 March 2014 ("Territorial
integrity of Ukraine"): Crimea is drawn inside Ukraine, and everything computed from the shapes (which
country a port or a mine falls in) follows the same border.

    russia, ukraine = crimea_to_ukraine(russia, ukraine)      # two shapely geometries in, two out

The function fails loudly if it does not find exactly one Crimea-sized piece in Russia's shape, so a new
edition of the source file cannot silently bring the wrong border back.
"""
from shapely.geometry import MultiPolygon, Polygon, box
from shapely.ops import unary_union

CRIMEA_BOX = box(32.3, 44.2, 36.8, 46.3)          # the peninsula, and nothing else of either country's shape


def crimea_to_ukraine(russia, ukraine):
    parts = list(russia.geoms) if isinstance(russia, MultiPolygon) else [russia]
    crimea = [p for p in parts if CRIMEA_BOX.contains(p.representative_point()) and CRIMEA_BOX.contains(p.centroid)]
    if len(crimea) != 1 or not (1.0 < crimea[0].area < 5.0):
        raise RuntimeError('Crimea not found as one piece of Russia in the source file (%d candidates): '
                           'check the border by hand before building' % len(crimea))
    rest = [p for p in parts if p is not crimea[0]]
    merged = unary_union([ukraine, crimea[0].buffer(0.02)])     # 0.02 degrees closes the seam at the isthmus
    if isinstance(merged, Polygon):
        merged = MultiPolygon([merged])
    return MultiPolygon(rest), merged
