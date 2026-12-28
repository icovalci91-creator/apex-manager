"""Il livello di difficolta' della carriera.

La squadra che si sceglie e' gia' una difficolta': con la Mercedes si parte in
discesa, con l'ultima della griglia no. Questo e' l'altro cursore, e tocca solo
chi gioca. Gli avversari non cambiano mai: lo stesso muretto, lo stesso
sviluppo, gli stessi soldi. Cambia quanto rendono il nostro sviluppo e i nostri
incassi, che sono le due cose da cui viene tutto il resto.

Non ci sono aiuti in pista: un sorpasso o una strategia riescono allo stesso
modo a ogni livello.
"""
from __future__ import annotations

# (nome, quanto rende lo sviluppo, quanto gli incassi commerciali, cosa vuol dire)
LIVELLI = {
    "facile": ("Facile", 1.18, 1.12,
               "lo sviluppo ci rende il 18% in piu', gli sponsor il 12%"),
    "normale": ("Normale", 1.0, 1.0,
                "le stesse regole per tutta la griglia"),
    "difficile": ("Difficile", 0.88, 0.92,
                  "lo sviluppo ci rende il 12% in meno, gli sponsor l'8%"),
}
PREDEFINITO = "normale"


def _livello(gs) -> tuple:
    return LIVELLI.get(getattr(gs, "difficolta", PREDEFINITO), LIVELLI[PREDEFINITO])


def nome(chiave: str) -> str:
    return LIVELLI.get(chiave, LIVELLI[PREDEFINITO])[0]


def spiega(chiave: str) -> str:
    return LIVELLI.get(chiave, LIVELLI[PREDEFINITO])[3]


def prossimo(chiave: str) -> str:
    giro = list(LIVELLI)
    return giro[(giro.index(chiave) + 1) % len(giro)] if chiave in giro else PREDEFINITO


def resa(gs, team) -> float:
    """Quanto rende lo sviluppo di questa squadra per via del livello scelto."""
    return _livello(gs)[1] if team is not None and team.is_player else 1.0


def incassi(gs, team) -> float:
    return _livello(gs)[2] if team is not None and team.is_player else 1.0
