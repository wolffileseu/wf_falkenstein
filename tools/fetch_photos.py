"""Downloads the CC0 photo textures that the generators work with: polyhaven.com for photo.py, ambientcg.com for wear_tex.py.
Usage: fetch_photos.py"""
import concurrent.futures as cf
import io
import json
import urllib.request
import zipfile

from common import *

DIR = BUILD / "downloads" / "polyhaven"
SURFACES = """green_metal_rust blue_metal_plate concrete_wall_006 concrete_wall_007 concrete_wall_008 dirty_concrete painted_plaster_wall white_plaster_02 brushed_concrete
concrete_pavement granular_concrete concrete_floor_worn_001 leather_white garage_floor poly_wool_herringbone hessian_230 ceiling_interior tarred_gravel asphalt_04
forrest_ground_01 leafy_grass brown_mud_03 rocks_ground_02 rock_face_03 mossy_rock corrugated_iron rusty_metal_02 oak_veneer_01 old_planks_02""".split()
PLANTS = []
STAINS = "Leaking001 Leaking004 Leaking007 Leaking009 SurfaceImperfections003 SurfaceImperfections012 SurfaceImperfections013".split()


def get(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "texture-fetch/1.0"}), timeout=90).read()


def fetch(name):
    plant = name in PLANTS
    files = json.loads(get(f"https://api.polyhaven.com/files/{name}"))
    for k, v in files.items():
        if isinstance(v, dict) and "1k" in v and any(q in k.lower() for q in (("diff", "alpha", "opac") if plant else ("diffuse",))):
            f = v["1k"].get("png" if plant else "jpg")
            p = DIR / "model" / name / f["url"].split("/")[-1] if plant else DIR / "diff" / f"{name}.jpg"
            if not p.exists():
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_bytes(get(f["url"]))
    return name



def stain(name):
    d = BUILD / "downloads" / "ambientcg" / name
    if not any(d.glob("*_Opacity.jpg")):
        d.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(io.BytesIO(get(f"https://ambientcg.com/get?file={name}_1K-JPG.zip"))) as z:
            for n in z.namelist():
                if n.endswith((".jpg", ".png")) and "/" not in n and "\\" not in n:
                    (d / n).write_bytes(z.read(n))
    return name


if __name__ == "__main__":
    with cf.ThreadPoolExecutor(4) as ex:
        print(len(list(ex.map(fetch, SURFACES + PLANTS))), "materials in", DIR.relative_to(ROOT))
        print(len(list(ex.map(stain, STAINS))), "stains")
