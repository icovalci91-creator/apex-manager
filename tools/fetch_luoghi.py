"""Scarica da OpenStreetMap i pezzi che rendono riconoscibile un circuito.

    python tools/fetch_luoghi.py                  # quelli che non ce l'hanno
    python tools/fetch_luoghi.py --only monza spa
    python tools/fetch_luoghi.py --force

`fetch_dintorni.py` prende le forme di quello che c'e' attorno, tutte uguali e
senza nome. Qui si prendono le poche cose che contano per nome: le piste vere,
anche quelle abbandonate come la sopraelevata di Monza, i ponti e le gallerie,
i moli, le piscine, le tribune e i palazzi che hanno un nome. Finiscono in
`dintorni/luoghi/<circuito>.json`, in chiaro perche' pesano poco e si leggono:
da li' `game/ui/luoghi.py` sa dove costruire i luoghi simbolo.

Stessa fonte e stessa licenza dei dintorni: (c) OpenStreetMap contributors, ODbL.
"""
from __future__ import annotations

import argparse
import json
import sys
import time

from fetch_dintorni import PAUSA, ROOT, TRACKS, Piano, _geo, riquadro, scarica, semplifica

USCITA = ROOT / "dintorni" / "luoghi"
MARGINE = 450.0              # metri attorno al tracciato: piu' in la' non si vede

QUERY = """[out:json][timeout:240];
(
  way["highway"="raceway"]({b});
  way["highway"]["tunnel"]({b});
  way["highway"]["bridge"]({b});
  way["man_made"~"^(bridge|pier|breakwater|tower|chimney|mast|water_tower)$"]({b});
  way["building"]["name"]({b});
  relation["building"]["name"]({b});
  way["building"="grandstand"]({b});
  way["leisure"~"^(marina|swimming_pool|stadium|pitch)$"]["name"]({b});
  way["leisure"="swimming_pool"]({b});
  way["tourism"~"^(attraction|artwork|theme_park|viewpoint)$"]({b});
  way["historic"]({b});
  way["attraction"]({b});
  node["attraction"]({b});
  node["historic"]["name"]({b});
  node["tourism"~"^(attraction|artwork)$"]["name"]({b});
  node["man_made"~"^(tower|chimney|lighthouse|obelisk|water_tower)$"]({b});
);
out geom qt;
"""

TIENI = ("name", "name:it", "highway", "raceway", "sport", "surface", "width", "layer", "bridge", "tunnel",
         "covered", "man_made", "building", "building:levels", "height", "leisure", "tourism",
         "historic", "attraction", "artwork_type", "disused", "abandoned", "incline", "roof:shape")


def stringi(geo: list) -> tuple:
    """Il riquadro stretto attorno al tracciato."""
    s, w, n, e = riquadro(geo)
    p = Piano((s + n) / 2, (w + e) / 2)
    a, b = MARGINE / 110540.0, MARGINE / p.mx
    lats, lons = [float(q[0]) for q in geo], [float(q[1]) for q in geo]
    return (round(min(lats) - a, 5), round(min(lons) - b, 5),
            round(max(lats) + a, 5), round(max(lons) + b, 5))


def elabora(risposta: dict, bbox: tuple) -> list:
    p = Piano((bbox[0] + bbox[2]) / 2, (bbox[1] + bbox[3]) / 2)
    voci = []
    for el in risposta.get("elements", []):
        tag = {k: v for k, v in (el.get("tags") or {}).items() if k in TIENI}
        if el["type"] == "node":
            punti = [(round(el["lat"], 6), round(el["lon"], 6))]
        elif el["type"] == "way":
            punti = _geo(el)
        else:
            esterni = [_geo(m) for m in el.get("members", []) if m.get("role") in ("outer", "")]
            punti = max(esterni, key=len, default=[])
        if not punti:
            continue
        punti = [[round(a, 6), round(b, 6)] for a, b in semplifica(punti, p, 0.8)]
        voci.append({"tag": tag, "p": punti})
    return voci


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--only", nargs="*", default=None, help="solo questi circuiti")
    ap.add_argument("--force", action="store_true", help="riscarica anche quelli gia' fatti")
    args = ap.parse_args()
    dati = json.loads(TRACKS.read_text(encoding="utf-8"))
    piste = [t for t in dati["tracks"] + dati["candidates"] if t.get("geo")]
    USCITA.mkdir(parents=True, exist_ok=True)
    for t in piste:
        dove = USCITA / f"{t['id']}.json"
        if (args.only and t["id"] not in args.only) or (dove.exists() and not args.force):
            continue
        bbox = stringi(t["geo"])
        print(f"{t['id']:<14}chiedo {bbox}...", flush=True)
        try:
            voci = elabora(scarica(QUERY.format(b=",".join(str(v) for v in bbox))), bbox)
        except Exception as ex:
            print(f"{t['id']:<14}non riuscito: {ex}")
            continue
        dove.write_text(json.dumps({"fonte": "(c) OpenStreetMap contributors, ODbL", "voci": voci},
                                   ensure_ascii=True, separators=(",", ":")), encoding="utf-8")
        print(f"{t['id']:<14}{len(voci)} voci ({dove.stat().st_size // 1024} kB)", flush=True)
        time.sleep(PAUSA)


if __name__ == "__main__":
    sys.path.insert(0, str(ROOT))
    main()
