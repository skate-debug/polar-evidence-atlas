#!/usr/bin/env python3
"""Convert the pinned Natural Earth land polygons on stdin to a compact globe mask."""

import base64
import json
import math
import sys


def span(ring, latitude):
    cuts = sorted(x1 + (x2 - x1) * (latitude - y1) / (y2 - y1)
                  for (x1, y1, *_), (x2, y2, *_) in zip(ring, ring[1:])
                  if (y1 > latitude) != (y2 > latitude))
    return zip(cuts[::2], cuts[1::2])


def main():
    source = json.load(sys.stdin)
    polygons = []
    for feature in source["features"]:
        geometry = feature["geometry"]
        rings = geometry["coordinates"]
        polygons.extend([rings] if geometry["type"] == "Polygon" else rings)
    width, height = 720, 360
    rows = bytearray(width * height // 8)
    for row in range(height):
        latitude = -90 + (row + .5) / 2
        cells = set()
        for exterior, *holes in polygons:
            land = set()
            for ring, target in [(exterior, land), *((hole, set()) for hole in holes)]:
                for west, east in span(ring, latitude):
                    start = max(0, math.ceil((west + 180) * 2 - .5))
                    end = min(width, math.ceil((east + 180) * 2 - .5))
                    target.update(range(start, end))
                if ring is not exterior:
                    land.difference_update(target)
            cells.update(land)
        for col in cells:
            bit = row * width + col
            rows[bit // 8] |= 1 << (bit % 8)
    packed = base64.b64encode(rows).decode("ascii")
    print(json.dumps([width, height, [packed[i:i + 128] for i in range(0, len(packed), 128)]], indent=2))


if __name__ == "__main__":
    main()
