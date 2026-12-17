import io, zipfile, json, os, sys, importlib.util
import shapefile
spec = importlib.util.spec_from_file_location("bm", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tools", "build_map.py")); bm = importlib.util.module_from_spec(spec); spec.loader.exec_module(bm)

def zipped(kind, fields, items):
    shp, shx, dbf = io.BytesIO(), io.BytesIO(), io.BytesIO()
    w = shapefile.Writer(shp=shp, shx=shx, dbf=dbf, shapeType=kind)
    for f in fields: w.field(f, "C")
    for geom, rec in items:
        (w.line if kind == shapefile.POLYLINE else w.poly)(geom); w.record(*rec)
    w.close(); z = io.BytesIO()
    with zipfile.ZipFile(z, "w") as zf:
        for ext, b in (("shp", shp), ("shx", shx), ("dbf", dbf)): zf.writestr("x." + ext, b.getvalue())
    z.seek(0); return zipfile.ZipFile(z)

sq = lambda x0, y0, x1, y1: [[(x0, y0), (x0, y1), (x1, y1), (x1, y0), (x0, y0)]]
fakes = {
  bm.ROADS: zipped(shapefile.POLYLINE, ["FULLNAME", "RTTYP", "MTFCC"], [
     ([[(-88.6, 42.14), (-88.43, 42.137), (-88.28, 42.066)]], ("I- 90", "I", "S1100")),
     ([[(-88.448, 42.314), (-88.428, 42.168), (-88.47, 41.89)]], ("State Rte 47", "S", "S1200")),
     ([[(-90.5, 40.0), (-90.4, 40.1)]], ("I- 74", "I", "S1100")),          # outside the box
     ([[(-88.3, 42.0), (-88.2, 42.0)]], ("Some Rd", "C", "S1200"))]),       # county road, skipped
  bm.COUNTY: zipped(shapefile.POLYGON, ["STATEFP", "NAME"], [(sq(-88.94, 42.15, -88.70, 42.50), ("17", n)) for n in bm.COUNTIES if n != "Cook"]
     + [(sq(-87.94, 41.64, -87.47, 42.02), ("17", "Cook")), (sq(-90, 40, -89.9, 40.1), ("17", "Peoria"))]),   # Cook reaches into the lake
  bm.PLACE: zipped(shapefile.POLYGON, ["NAME"], [(sq(-88.46, 42.15, -88.40, 42.19), ("Huntley",)), (sq(-87.94, 41.64, -87.52, 42.02), ("Chicago",))]),
  bm.COAST: zipped(shapefile.POLYLINE, ["NAME"], [([[(-87.6, 42.6), (-87.62, 41.9), (-87.5, 41.4)]], ("Great Lakes",))]),
}
bm.fetch = lambda url: fakes[url]
import tempfile; d = tempfile.mkdtemp(); os.makedirs(d + "/data"); os.chdir(d)
bm.main()
m = json.load(open("data/map.json"))
names = [r["name"] for r in m["roads"]]
assert names == ["I- 90", "State Rte 47"], names
assert all(S <= p[0] <= N for r in m["roads"] for l in r["lines"] for p in l for S, N in [(41.45, 42.56)])
assert len(m["counties"]) == 6 and m["lake"] and {p["name"] for p in m["places"]} == {"Huntley", "Chicago"}
cook = next(c for c in m["counties"] if c["name"] == "Cook")
east = max(p[1] for r in cook["rings"] for p in r)
assert east < -87.54, f"Cook should stop at the fake shoreline (about -87.56), not run to -87.47: {east}"
assert min(p[1] for r in cook["rings"] for p in r) < -87.9, "but keep its land"

print("self-check passed")
