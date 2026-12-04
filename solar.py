"""คำนวณแดดทั้งปีของพื้นผิวเอียง (สูตร NOAA + โมเดลท้องฟ้าโปร่ง Meinel).

ใช้อัลกอริทึมเดียวกับหน้าเว็บ (static/index.html):
- ตำแหน่งดวงอาทิตย์: สูตร NOAA (equation of time, declination, hour angle)
- สุ่มตัวอย่างทุก 6 วัน x ทุก 15 นาที
- แสงตรง = 1353 * 0.7^(AM^0.678), แสงกระจาย = 10% ของแสงตรงแนวราบ, albedo = 0.2
ไม่รวมเมฆ และไม่รวมเงาบัง
"""
from functools import lru_cache

import numpy as np

R = np.pi / 180
DAYS = np.arange(3, 366, 6)
MINS = np.arange(0, 1440, 15)
# kWh/m2/ปี = ผลรวม W/m2 ของตัวอย่าง x (365 / จำนวนวันที่สุ่ม) x (15/60 ชม.) / 1000
K = 365 / len(DAYS) * 0.25 / 1000

AZ_GRID = np.arange(0, 360, 5.0)
TILT_GRID = np.arange(0, 61, 1.0)


def _samples(lat: float, lon: float, tz: float):
    D, M = np.meshgrid(DAYS, MINS, indexing="ij")
    D = D.ravel().astype(float)
    M = M.ravel().astype(float)
    g = 2 * np.pi / 365 * (D - 1 + (M / 60 - 12) / 24)
    eqt = 229.18 * (0.000075 + 0.001868 * np.cos(g) - 0.032077 * np.sin(g)
                    - 0.014615 * np.cos(2 * g) - 0.040849 * np.sin(2 * g))
    d = (0.006918 - 0.399912 * np.cos(g) + 0.070257 * np.sin(g) - 0.006758 * np.cos(2 * g)
         + 0.000907 * np.sin(2 * g) - 0.002697 * np.cos(3 * g) + 0.00148 * np.sin(3 * g))
    tst = (M + eqt + 4 * lon - 60 * tz) % 1440
    ha = (tst / 4 - 180) * R
    la = lat * R
    cz = np.clip(np.sin(la) * np.sin(d) + np.cos(la) * np.cos(d) * np.cos(ha), -1, 1)
    zen_deg = np.degrees(np.arccos(cz))
    az = (np.arctan2(np.sin(ha), np.cos(ha) * np.sin(la) - np.tan(d) * np.cos(la)) + np.pi) % (2 * np.pi)
    up = (90 - zen_deg) > 0
    cz, zen_deg, az = cz[up], zen_deg[up], az[up]
    sz = np.sqrt(1 - cz * cz)
    am = 1 / (cz + 0.50572 * (96.07995 - zen_deg) ** -1.6364)
    dni = 1353 * 0.7 ** (am ** 0.678)
    dhi = 0.1 * dni * cz
    return cz, sz, az, dni, dhi


def _annual_grid(s, azs, tilts):
    """พลังงานต่อปี (kWh/m2/ปี) เป็นเมทริกซ์ [len(azs), len(tilts)]"""
    cz, sz, sa, dni, dhi = s
    t = np.asarray(tilts, float) * R
    ct, st = np.cos(t), np.sin(t)
    diff = dhi[:, None] * (1 + ct) / 2
    refl = (dni * cz + dhi)[:, None] * 0.2 * (1 - ct) / 2
    out = np.empty((len(azs), len(t)))
    for i, a in enumerate(azs):
        ci = cz[:, None] * ct + (sz * np.cos(sa - a * R))[:, None] * st
        out[i] = (dni[:, None] * np.maximum(ci, 0) + diff + refl).sum(axis=0) * K
    return out


@lru_cache(maxsize=256)
def _context(lat: float, lon: float, tz: float):
    s = _samples(lat, lon, tz)
    grid = _annual_grid(s, AZ_GRID, TILT_GRID)
    i, j = np.unravel_index(np.argmax(grid), grid.shape)
    best = {"azimuth_deg": float(AZ_GRID[i]), "tilt_deg": float(TILT_GRID[j]),
            "annual_kwh_per_m2": float(grid[i, j])}
    return s, best


def rating(pct: float):
    if pct >= 95:
        return "excellent", "เหมาะติดแผงมาก"
    if pct >= 85:
        return "good", "ใช้ได้"
    return "poor", "ไม่แนะนำ"


def analyze(lat: float, lon: float, tz: float, facets: list[dict]) -> dict:
    s, best = _context(round(lat, 3), round(lon, 3), float(tz))
    rows = []
    for i, f in enumerate(facets, 1):
        kwh = float(_annual_grid(s, [f["azimuth"] % 360], [f["tilt"]])[0, 0])
        pct = kwh / best["annual_kwh_per_m2"] * 100
        code, th = rating(pct)
        row = {"id": i, "name": f.get("name"), "azimuth_deg": f["azimuth"], "tilt_deg": f["tilt"],
               "annual_kwh_per_m2": round(kwh, 1), "percent_of_best": round(pct, 1),
               "rating": code, "rating_th": th}
        area = f.get("area_m2")
        if area:
            row["area_m2"] = area
            row["annual_kwh_total"] = round(kwh * area, 1)
        rows.append(row)
    order = sorted(rows, key=lambda r: -r["annual_kwh_per_m2"])
    for rank, r in enumerate(order, 1):
        r["rank"] = rank
    total = sum(r.get("annual_kwh_total", 0) for r in rows)
    if total:
        for r in rows:
            if "annual_kwh_total" in r:
                r["share_of_total_pct"] = round(r["annual_kwh_total"] / total * 100, 1)
    top, low = order[0], order[-1]

    def label(r):
        return f"#{r['id']}" + (f" ({r['name']})" if r.get("name") else "")

    if len(rows) > 1:
        en = (f"Best facet: {label(top)} at {top['percent_of_best']}% of the best possible orientation; "
              f"worst: {label(low)} at {low['percent_of_best']}%.")
        th = (f"ด้านที่ได้แดดมากที่สุด: {label(top)} ได้ {top['percent_of_best']}% ของค่าสูงสุดที่เป็นไปได้ "
              f"ด้านที่น้อยที่สุด: {label(low)} ได้ {low['percent_of_best']}%")
    else:
        en = f"Facet {label(top)} receives {top['percent_of_best']}% of the best possible orientation."
        th = f"หลังคาด้าน {label(top)} ได้ {top['percent_of_best']}% ของค่าสูงสุดที่เป็นไปได้"
    return {
        "location": {"latitude": lat, "longitude": lon, "timezone_utc_offset": tz},
        "best_orientation": {k: round(v, 1) for k, v in best.items()},
        "facets": rows,
        "ranking": [r["id"] for r in order],
        "best_facet_id": top["id"],
        "worst_facet_id": low["id"],
        "summary": en,
        "summary_th": th,
        "model": {
            "sun_position": "NOAA solar position equations",
            "irradiance": "Meinel clear-sky model, diffuse = 10% of direct horizontal, albedo 0.2",
            "includes_clouds": False,
            "includes_shading": False,
            "note": "Values are clear-sky incident energy on the roof surface (kWh/m2/year). "
                    "Use them to compare facets, not as a forecast of generated electricity.",
        },
    }
