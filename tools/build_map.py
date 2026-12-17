"""Builds data/map.json: PlowWatch's own base map, so it needs no map tiles (same idea as NITABot).

Source: US Census Bureau TIGER/Line 2023 (public domain).
  - PRISECROADS for Illinois: interstates, US highways and state routes, as real road lines.
  - COUNTY (national): the real outlines of Boone, McHenry, DeKalb, Kane, DuPage and Cook.
  - PLACE for Illinois: city and village boundaries, drawn faintly under the roads.
  - COASTLINE (national): Lake Michigan's shoreline.
Runs on GitHub (see .github/workflows/map.yml) because census.gov can't be reached from everywhere.

Output, all points as [lat, lon]:
  box:      [S, W, N, E]
  lake:     rings of Lake Michigan, cut to the box
  counties: [{name, rings}]
  places:   [{name, rings}]
  roads:    [{name, kind, lines}]   kind: "I" interstate, "U" US highway, "S" state route
"""
import io, json, math, sys, urllib.request, zipfile
import shapefile  # pyshp

YEAR = "2023"
BASE = f"https://www2.census.gov/geo/tiger/TIGER{YEAR}"
ROADS = f"{BASE}/PRISECROADS/tl_{YEAR}_17_prisecroads.zip"
COUNTY = f"{BASE}/COUNTY/tl_{YEAR}_us_county.zip"
PLACE = f"{BASE}/PLACE/tl_{YEAR}_17_place.zip"
COAST = f"{BASE}/COASTLINE/tl_{YEAR}_us_coastline.zip"

S, N, W, E = 41.45, 42.56, -89.05, -87.45   # matches REGION_BOUNDS in index.html
OPEN_LAKE = (-87.55, 41.90)                 # a point offshore from downtown: certainly lake
COUNTIES = {"Boone", "McHenry", "DeKalb", "Kane", "DuPage", "Cook"}
ROAD_M, BORDER_M, TOWN_M = 12, 6, 12        # simplification, metres: county lines and the shore stay smooth


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "plowwatch map builder (+https://github.com/evan-dawkins/plowwatch)"})
    return zipfile.ZipFile(io.BytesIO(urllib.request.urlopen(req, timeout=600).read()))


def reader(z):
    base = [n[:-4] for n in z.namelist() if n.endswith(".shp")][0]
    return shapefile.Reader(shp=io.BytesIO(z.read(base + ".shp")), dbf=io.BytesIO(z.read(base + ".dbf")),
                            shx=io.BytesIO(z.read(base + ".shx")))


def parts(shape):
    idx = list(shape.parts) + [len(shape.points)]
    return [shape.points[idx[i]:idx[i + 1]] for i in range(len(idx) - 1)]


def rdp(pts, eps_m):
    """Simplify a run of (lon, lat) points; eps in metres."""
    if len(pts) < 3:
        return pts
    lat0 = math.radians(sum(p[1] for p in pts) / len(pts))
    xy = [(p[0] * 111320 * math.cos(lat0), p[1] * 110540) for p in pts]
    keep = [False] * len(pts); keep[0] = keep[-1] = True
    stack = [(0, len(pts) - 1)]
    while stack:
        a, b = stack.pop()
        (ax, ay), (bx, by) = xy[a], xy[b]
        dx, dy = bx - ax, by - ay; L = math.hypot(dx, dy)
        best, bi = -1, -1
        for i in range(a + 1, b):
            d = abs(dy * (xy[i][0] - ax) - dx * (xy[i][1] - ay)) / L if L > 1 else math.hypot(xy[i][0] - ax, xy[i][1] - ay)
            if d > best:
                best, bi = d, i
        if best > eps_m:
            keep[bi] = True; stack += [(a, bi), (bi, b)]
    return [p for p, k in zip(pts, keep) if k]


def latlon(pts):
    return [[round(p[1], 5), round(p[0], 5)] for p in pts]


def touches(bbox):
    x0, y0, x1, y1 = bbox
    return not (x1 < W or x0 > E or y1 < S or y0 > N)


def main():
    from shapely.geometry import LineString, Point, Polygon, box
    from shapely.ops import polygonize, unary_union
    frame = box(W, S, E, N)

    def clip_line(pts):
        g = LineString(pts).intersection(frame)
        if g.is_empty:
            return []
        geoms = getattr(g, "geoms", [g])
        return [list(x.coords) for x in geoms if x.geom_type == "LineString" and len(x.coords) > 1]

    def clip_ring(pts):
        if len(pts) < 4:
            return []
        g = Polygon(pts).buffer(0).intersection(frame)
        if g.is_empty:
            return []
        return [list(x.exterior.coords) for x in getattr(g, "geoms", [g]) if x.geom_type == "Polygon"]

    # Roads: group every piece by its signed route name (I- 90, US Hwy 20, State Rte 47, ...)
    roads = {}
    r = reader(fetch(ROADS))
    names = [f[0] for f in r.fields[1:]]
    for rec, shp in zip(r.records(), r.shapes()):
        if not touches(shp.bbox):
            continue
        d = dict(zip(names, rec))
        kind = (d.get("RTTYP") or "").strip()
        if kind not in ("I", "U", "S"):
            continue
        name = (d.get("FULLNAME") or "").strip() or "Unnamed highway"
        key = (name, kind)
        for part in parts(shp):
            for piece in clip_line(part):
                s = rdp(piece, ROAD_M)
                if len(s) > 1:
                    roads.setdefault(key, []).append(latlon(s))
    roads = [{"name": k[0], "kind": k[1], "lines": v} for k, v in sorted(roads.items())]
    if not any(x["kind"] == "I" and "90" in x["name"] for x in roads):
        sys.exit("I-90 is missing from the road file: stopping rather than drawing a map without it")

    lines = []
    for shp in reader(fetch(COAST)).shapes():
        if touches(shp.bbox):
            for part in parts(shp):
                if len(part) > 1:
                    g = LineString(part).intersection(frame)
                    if not g.is_empty:
                        lines.append(g)
    lake, water = [], []
    for f in polygonize(unary_union(lines + [frame.boundary])):
        if f.contains(Point(*OPEN_LAKE)):
            water.append(f)
            s = rdp(list(f.exterior.coords), BORDER_M)
            if len(s) >= 4:
                lake.append(latlon(s))
    if not lake:
        sys.exit("No Lake Michigan polygon found: stopping")

    water = unary_union(water)
    counties = []
    c = reader(fetch(COUNTY))
    names = [f[0] for f in c.fields[1:]]
    for rec, shp in zip(c.records(), c.shapes()):
        d = dict(zip(names, rec))
        if d["STATEFP"] != "17" or d["NAME"] not in COUNTIES:
            continue
        # County lines run out into Lake Michigan (Cook's goes to the state line); cut them back to the shore.
        land = unary_union([Polygon(p).buffer(0) for p in parts(shp) if len(p) > 3]).difference(water).intersection(frame)
        rings = [latlon(rdp(list(g.exterior.coords), BORDER_M)) for g in getattr(land, "geoms", [land]) if g.geom_type == "Polygon" and g.area > 1e-6]
        counties.append({"name": d["NAME"], "rings": rings})
    if len(counties) != len(COUNTIES):
        sys.exit(f"Expected 6 counties, found {sorted(x['name'] for x in counties)}")

    places = []
    p = reader(fetch(PLACE))
    names = [f[0] for f in p.fields[1:]]
    for rec, shp in zip(p.records(), p.shapes()):
        d = dict(zip(names, rec))
        if not touches(shp.bbox):
            continue
        rings = []
        for part in parts(shp):
            for ring in clip_ring(part):
                s = rdp(ring, TOWN_M)
                if len(s) >= 4:
                    rings.append(latlon(s))
        if rings:
            places.append({"name": d["NAME"], "rings": rings})
    places.sort(key=lambda x: x["name"])


    out = {"source": "US Census Bureau TIGER/Line " + YEAR, "box": [S, W, N, E],
           "lake": lake, "counties": counties, "places": places, "roads": roads}
    json.dump(out, open("data/map.json", "w"), separators=(",", ":"))
    pts = sum(len(l) for x in roads for l in x["lines"])
    print(f"roads: {len(roads)} routes, {pts} points; counties: {len(counties)}; places: {len(places)}; lake rings: {len(lake)}")


if __name__ == "__main__":
    main()
