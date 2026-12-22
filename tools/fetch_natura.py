"""Prepara le foglie e la corteccia degli alberi della vista 3D, in assets/natura/.

    python tools/fetch_natura.py CARTELLA_DI_EZ_TREE

I rametti fotografati (quercia, frassino, pino) e la corteccia vengono da
ez-tree (https://github.com/dgreenheck/ez-tree, licenza MIT): la cartella e'
quella del pacchetto npm scompattato (`npm pack @dgreenheck/ez-tree`). Un
rametto solo, steso su un cartoncino di tre metri, ha foglie grandi come
piatti: qui se ne compongono molti piu' piccoli in un ciuffo folto, che e'
quello che il gioco stende sui rami. Serve Pillow, che il gioco invece non usa.
"""
from __future__ import annotations

import shutil
import sys
from pathlib import Path

import numpy as np
from PIL import Image

LATO = 512
FUORI = Path(__file__).resolve().parent.parent / "assets" / "natura"
# nome nostro, nome loro, quanti rametti, quanto grandi, quanto si girano
CIUFFI = (("quercia", "oak", 30, 0.40, 75), ("frassino", "ash", 30, 0.40, 75),
          ("pino", "pine", 16, 0.50, 50))


def ciuffo(rametto: Image.Image, quanti: int, scala: float, giro: float,
           seme: int) -> Image.Image:
    caso = np.random.default_rng(seme)
    tela = Image.new("RGBA", (LATO, LATO))
    lato = int(LATO * scala)
    base = rametto.convert("RGBA").resize((lato, lato), Image.LANCZOS)
    for k in range(quanti):
        # i primi stanno sotto, e sono in ombra
        luce = caso.uniform(0.40, 0.65) if k <= quanti // 3 else caso.uniform(0.62, 1.08)
        pezzo = np.array(base.rotate(caso.uniform(-giro, giro), expand=True)).astype(float)
        pezzo[..., :3] *= luce
        pezzo = Image.fromarray(np.clip(pezzo, 0, 255).astype(np.uint8), "RGBA")
        x = 256 + caso.normal() * 82
        y = 90 + caso.uniform(0, 1) * 330
        tela.alpha_composite(pezzo, (
            int(np.clip(x - pezzo.width / 2, 0, LATO - 1 - pezzo.width)),
            int(np.clip(y - pezzo.height / 2, 0, LATO - 1 - pezzo.height))))
    # dove non c'e' foglia si stende il colore medio: se no, rimpicciolendo,
    # il nero del vuoto fa un bordo scuro attorno a ogni foglia
    a = np.array(tela).astype(float)
    medio = a[a[..., 3] > 128][:, :3].mean(0)
    k = a[..., 3:] / 255.0
    a[..., :3] = a[..., :3] * k + medio * (1 - k)
    return Image.fromarray(a.astype(np.uint8), "RGBA")


def main() -> int:
    if len(sys.argv) != 2:
        print(__doc__)
        return 1
    radice = Path(sys.argv[1])
    lib = radice / "src" / "lib" / "assets"
    FUORI.mkdir(parents=True, exist_ok=True)
    for i, (nome, loro, quanti, scala, giro) in enumerate(CIUFFI):
        rametto = Image.open(lib / "leaves" / f"{loro}_color.png")
        ciuffo(rametto, quanti, scala, giro, i + 4).save(FUORI / f"{nome}.png")
    Image.open(lib / "bark" / "oak_color_1k.jpg").convert("RGB").resize(
        (LATO, LATO), Image.LANCZOS).save(FUORI / "corteccia.jpg", quality=90)
    shutil.copy(radice / "LICENSE", FUORI / "LICENZA-ez-tree.txt")
    return 0


if __name__ == "__main__":
    sys.exit(main())
