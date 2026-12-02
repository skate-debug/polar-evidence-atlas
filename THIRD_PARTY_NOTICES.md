# Third-party notices

## ThreeUI Community

The atlas interface was independently implemented after studying interaction
and layout patterns in ThreeUI Community. No ThreeUI runtime code, bundled
media, remote catalog thumbnails, or font files are included in this project.

ThreeUI Community is available under the MIT License:

- Project: https://github.com/MengTo/threeui
- License: https://github.com/MengTo/threeui/blob/main/LICENSE

The acknowledgment in the atlas footer and README is retained as a transparent
design credit.

## Natural Earth

`web/land-mask.json` is an orthographic globe rendering input derived from the
Natural Earth [1:110m land polygons](https://www.naturalearthdata.com/downloads/110m-physical-vectors/110m-land/).
Its pinned source is [`v5.1.2/geojson/ne_110m_land.geojson`](https://github.com/nvkelso/natural-earth-vector/blob/v5.1.2/geojson/ne_110m_land.geojson).
Natural Earth vector data are in the [public domain](https://www.naturalearthdata.com/about/terms-of-use/).
For reproducibility, pipe the pinned GeoJSON into `python3 scripts/build_land_mask.py`.
The illustration has no political borders; its orientation marks are not sampling coordinates.

## Scholarly metadata

- DOI metadata is retrieved using DOI content negotiation and is commonly
  supplied by Crossref: https://www.crossref.org/documentation/retrieve-metadata/
- Candidate discovery metadata is retrieved through the Europe PMC REST API:
  https://europepmc.org/RestfulWebService
- Europe PMC explains that reuse of article material remains subject to the
  copyright holder's terms: https://dev.europepmc.org/Copyright

The committed files under `data/public/` retain only bibliographic and
discovery fields needed to reproduce the atlas. Abstract and full-text fields
are deliberately removed. All scientific works should be cited through their
DOI or other original identifier.
