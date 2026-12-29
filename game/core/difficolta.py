"""Il livello di difficolta' della carriera: quanto in fretta crescono gli altri.

In pista non cambia niente a nessun livello: chi va forte lo decide la
macchina, e un sorpasso o una strategia riescono allo stesso modo. E non cambia
niente per chi gioca: il suo sviluppo e i suoi soldi rendono sempre uguale.

Cambia il passo di chi insegue e di chi scappa. Le squadre del computer
lavorano come sempre, con la loro gente e i loro attrezzi, ma da ogni pacchetto
tirano fuori un po' meno o un po' di piu'. La prima gara e' quindi la stessa a
ogni livello, perche' le macchine di partenza sono quelle: la differenza si
sente gara dopo gara, e soprattutto da un anno all'altro.
"""
from __future__ import annotations

# (nome, quanto rende lo sviluppo degli avversari, cosa vuol dire)
LIVELLI = {
    "facile": ("Facile", 0.82, "gli avversari sviluppano un po' piu' piano di noi"),
    "normale": ("Normale", 1.0, "gli avversari crescono con le nostre stesse regole"),
    "difficile": ("Difficile", 1.15, "gli avversari sviluppano un po' piu' in fretta di noi"),
}
PREDEFINITO = "normale"


def _livello(gs) -> tuple:
    return LIVELLI.get(getattr(gs, "difficolta", PREDEFINITO), LIVELLI[PREDEFINITO])


def nome(chiave: str) -> str:
    return LIVELLI.get(chiave, LIVELLI[PREDEFINITO])[0]


def spiega(chiave: str) -> str:
    return LIVELLI.get(chiave, LIVELLI[PREDEFINITO])[2]


def prossimo(chiave: str) -> str:
    giro = list(LIVELLI)
    return giro[(giro.index(chiave) + 1) % len(giro)] if chiave in giro else PREDEFINITO


def resa(gs, team) -> float:
    """Quanto rende lo sviluppo di questa squadra per via del livello scelto."""
    return 1.0 if team is None or team.is_player else _livello(gs)[1]
