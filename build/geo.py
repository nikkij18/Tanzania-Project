"""Turns the downloaded map data in build/data/ into compact SVG paths (build/geo.js).

Sources: Natural Earth via world-atlas 2.0.2 (land/countries 50m + 10m), Natural Earth 50m lakes,
geoBoundaries gbOpen TZA ADM2 (Tanzania NBS / UN OCHA ROSA, 2021).
Projection matches the page: x = (lon - 37.2) * 2000, y = (-4 - lat) * 2000.
"""
import json, math, pathlib

D = pathlib.Path(__file__).resolve().parent / "data"
X = lambda lon: (lon - 37.2) * 2000
Y = lambda lat: (-4 - lat) * 2000


def topo_arcs(t):
    (sx, sy), (tx, ty) = t["transform"]["scale"], t["transform"]["translate"]
    out = []
    for arc in t["arcs"]:
        x = y = 0
        pts = []
        for dx, dy in arc:
            x += dx; y += dy
            pts.append((x * sx + tx, y * sy + ty))
        out.append(pts)
    return out


def ring_from(arcs, idx):
    pts = []
    for i in idx:
        a = arcs[i] if i >= 0 else arcs[~i][::-1]
        pts.extend(a if not pts else a[1:])
    return pts


def polys(geom, arcs):
    if geom["type"] == "Polygon":
        return [[ring_from(arcs, r) for r in geom["arcs"]]]
    if geom["type"] == "MultiPolygon":
        return [[ring_from(arcs, r) for r in p] for p in geom["arcs"]]
    return []


def dp(pts, tol):
    if len(pts) < 3:
        return pts
    keep = [False] * len(pts); keep[0] = keep[-1] = True
    stack = [(0, len(pts) - 1)]
    while stack:
        a, b = stack.pop()
        (x1, y1), (x2, y2) = pts[a], pts[b]
        dx, dy = x2 - x1, y2 - y1
        L = math.hypot(dx, dy) or 1e-12
        best, bi = -1, -1
        for i in range(a + 1, b):
            x, y = pts[i]
            d = abs(dy * x - dx * y + x2 * y1 - y2 * x1) / L if L > 1e-12 else math.hypot(x - x1, y - y1)
            if d > best:
                best, bi = d, i
        if best > tol:
            keep[bi] = True
            stack += [(a, bi), (bi, b)]
    return [p for p, k in zip(pts, keep) if k]


def area(r):
    return abs(sum(r[i][0] * r[i - 1][1] - r[i - 1][0] * r[i][1] for i in range(len(r)))) / 2


def clip(ring, x0, y0, x1, y1):  # Sutherland-Hodgman, lon/lat box
    def run(pts, inside, inter):
        out = []
        for i, cur in enumerate(pts):
            prev = pts[i - 1]
            if inside(cur):
                if not inside(prev): out.append(inter(prev, cur))
                out.append(cur)
            elif inside(prev):
                out.append(inter(prev, cur))
        return out
    def ix(xv):
        return lambda p, q: (xv, p[1] + (q[1] - p[1]) * (xv - p[0]) / (q[0] - p[0]))
    def iy(yv):
        return lambda p, q: (p[0] + (q[0] - p[0]) * (yv - p[1]) / (q[1] - p[1]), yv)
    pts = ring
    for inside, inter in ((lambda p: p[0] >= x0, ix(x0)), (lambda p: p[0] <= x1, ix(x1)),
                          (lambda p: p[1] >= y0, iy(y0)), (lambda p: p[1] <= y1, iy(y1))):
        if not pts: break
        pts = run(pts, inside, inter)
    return pts


def path(rings, closed=True):
    s = []
    for r in rings:
        if len(r) < 2: continue
        s.append("M" + "L".join(f"{round(X(lo))} {round(Y(la))}" for lo, la in r) + ("Z" if closed else ""))
    return "".join(s)


def in_box(p, box):
    return box[0] <= p[0] <= box[2] and box[1] <= p[1] <= box[3]


AFR = (-25, -42, 65, 42)  # lon0, lat0, lon1, lat1: finer detail here

# ---- world land (50m)
t = json.loads((D / "land-50m.json").read_text())
arcs = topo_arcs(t)
world = []
for g in t["objects"]["land"]["geometries"]:
    for p in polys(g, arcs):
        for r in p:
            fine = any(in_box(q, AFR) for q in r[::5])
            if not fine and area(r) < 4: continue
            s = dp(r, 0.03 if fine else 0.15)
            if len(s) >= 3: world.append(s)
WORLD_LAND = path(world)

# ---- country borders (50m): arcs shared by two countries, Africa + Arabia only
t = json.loads((D / "countries-50m.json").read_text())
arcs = topo_arcs(t)
use = {}
tz_rings = []
for g in t["objects"]["countries"]["geometries"]:
    seen = set()
    def walk(a):
        if isinstance(a, int):
            seen.add(a if a >= 0 else ~a)
        else:
            for b in a: walk(b)
    walk(g.get("arcs", []))
    for a in seen: use[a] = use.get(a, 0) + 1
    if g.get("properties", {}).get("name") == "Tanzania":
        for p in polys(g, arcs):
            tz_rings += [dp(r, 0.01) for r in p if area(r) > 0.002]
borders = [dp(arcs[a], 0.02) for a, n in use.items() if n >= 2 and in_box(arcs[a][len(arcs[a]) // 2], AFR)]
WORLD_BORDERS = path(borders, closed=False)
TZ_OUTLINE = path(tz_rings)

# ---- lakes (50m, Africa)
lk = json.loads((D / "lakes-50m.geojson").read_text())
lakes = []
for f in lk["features"]:
    g = f["geometry"]
    ps = g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]
    for p in ps:
        r = [tuple(c[:2]) for c in p[0]]
        if in_box(r[0], AFR) and area(r) > 0.15:
            lakes.append(dp(r, 0.02))
LAKES = path(lakes)

# ---- detail map (10m): land clipped to the detail box, Tanzania-Kenya border
BOX = (36.6, -7.3, 41.3, -3.2)
t = json.loads((D / "land-10m.json").read_text())
arcs = topo_arcs(t)
dl = []
for g in t["objects"]["land"]["geometries"]:
    for p in polys(g, arcs):
        for r in p:
            if not any(in_box(q, BOX) for q in r) and not (min(q[0] for q in r) < BOX[0] and max(q[0] for q in r) > BOX[2]):
                continue
            c = clip(r, *BOX)
            if len(c) >= 3 and area(c) > 1e-5:
                dl.append(dp(c, 0.002))
DETAIL_LAND = path(dl)

t = json.loads((D / "countries-10m.json").read_text())
arcs = topo_arcs(t)
geo = {g.get("properties", {}).get("name"): g for g in t["objects"]["countries"]["geometries"]}
def arcset(g):
    s = set()
    def walk(a):
        if isinstance(a, int): s.add(a if a >= 0 else ~a)
        else:
            for b in a: walk(b)
    walk(g["arcs"]); return s
shared = arcset(geo["Tanzania"]) & arcset(geo["Kenya"])
DETAIL_KE = path([dp(arcs[a], 0.002) for a in shared], closed=False)

# ---- districts (geoBoundaries ADM2)
gb = json.loads((D / "tza-adm2.geojson").read_text())
TANGA = ["Muheza", "Mkinga", "Tanga Urban", "Pangani", "Korogwe", "Korogwe Township Authority", "Lushoto", "Handeni", "Handeni Mji", "Kilindi"]
districts, muheza, region = [], None, []
for f in gb["features"]:
    n = f["properties"]["shapeName"]
    g = f["geometry"]
    ps = g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]
    rings = [dp([tuple(c[:2]) for c in p[0]], 0.0015) for p in ps]
    if not any(in_box(q, (37.0, -7.0, 41.0, -3.4)) for r in rings for q in r): continue
    if n == "Muheza":
        muheza = max(rings, key=area)
    if n in TANGA:
        region += [dp(r, 0.004) for r in rings if area(r) > 1e-4]
    districts += rings
DISTRICTS = path(districts)
MUHEZA = path([muheza])
mx = sum(p[0] for p in muheza) / len(muheza); my = sum(p[1] for p in muheza) / len(muheza)
bb = (min(p[0] for p in muheza), min(p[1] for p in muheza), max(p[0] for p in muheza), max(p[1] for p in muheza))
MUHEZA_LL = [[round(lo, 4), round(la, 4)] for lo, la in muheza]

out = "const GEO=" + json.dumps(dict(WORLD_LAND=WORLD_LAND, WORLD_BORDERS=WORLD_BORDERS, TZ_OUTLINE=TZ_OUTLINE, LAKES=LAKES,
      DETAIL_LAND=DETAIL_LAND, DETAIL_KE=DETAIL_KE, DISTRICTS=DISTRICTS, MUHEZA=MUHEZA, MUHEZA_LL=MUHEZA_LL, TANGA_REGION=path(region))) + ";"
(D.parent / "geo.js").write_text(out)
for k, v in dict(WORLD_LAND=WORLD_LAND, WORLD_BORDERS=WORLD_BORDERS, TZ_OUTLINE=TZ_OUTLINE, LAKES=LAKES, DETAIL_LAND=DETAIL_LAND,
                 DETAIL_KE=DETAIL_KE, DISTRICTS=DISTRICTS, MUHEZA=MUHEZA).items():
    print(f"{k:14s} {len(v)/1000:7.1f} KB")
print("Muheza centroid", round(mx, 3), round(my, 3), "bbox", [round(v, 3) for v in bb])
