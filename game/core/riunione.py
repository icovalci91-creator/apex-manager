"""La riunione tecnica del lunedi': cinque punti all'ordine del giorno.

Dove siamo, cosa stiamo sviluppando, cosa non va, cosa si puo' fare, e dove
stiamo andando. A ogni punto parla chi ne risponde, e dice quello che c'e' nei
numeri della squadra: qui non si inventa niente, si mette in fila quello che i
reparti sanno gia'.

Le soluzioni sono proposte che si possono approvare al tavolo. Se ne approvano
due per riunione, non di piu': dieci priorita' sono nessuna priorita', e il
martedi' qualcuno quel lavoro lo deve fare davvero. Quando la riunione non la
guida chi gioca le prende il team principal, con le stesse regole.
"""
from __future__ import annotations

from .. import config as C
from . import intesa

PUNTI = (("situazione", "Situazione"), ("sviluppi", "Sviluppi"), ("problemi", "Problemi"),
         ("soluzioni", "Soluzioni"), ("futuro", "Futuro"))
QUANTE = 2               # soluzioni che si possono approvare in una riunione
STANZA = 0.4             # M$: farli lavorare insieme per una settimana
VERBALI = 8


def _voce(team, ruolo: str, frase: str, tono: str = "") -> dict:
    s = team.role(ruolo)
    return {"chi": s.name if s else "Il reparto",
            "ruolo": intesa.NOMI_RUOLO.get(ruolo, ""), "frase": frase, "tono": tono}


def _pezzo(part: str) -> str:
    return C.CAR_PARTS[part]["label"].lower()


def _capo(part: str) -> str:
    p = C.CAR_PARTS[part]
    return "head_of_aero" if p["aero"] >= max(p["mech"], p["pu"]) else "chief_designer"


def stato(gs, team) -> dict:
    """La riunione di questa settimana: cosa si e' gia' approvato."""
    r = team.riunione or {}
    if r.get("gara") != gs.round or r.get("stagione") != gs.season:
        r = {"gara": gs.round, "stagione": gs.season, "prese": [],
             "verbali": list(r.get("verbali") or [])}
        team.riunione = r
    return r


# --------------------------------------------------------------- i primi tre punti
def situazione(gs, team) -> list:
    from . import engineering, officina
    fuori = []
    posto = gs.position_of(team.id)
    ordine = sorted(gs.teams.values(), key=lambda t: -t.car.rating)
    vale = ordine.index(team) + 1
    if gs.round:
        come = ("stiamo raccogliendo piu' di quello che vale la macchina" if posto < vale else
                "stiamo raccogliendo meno di quello che vale la macchina" if posto > vale else
                "siamo esattamente dove dice la macchina")
        fuori.append(_voce(team, "team_principal",
                           f"Siamo {posto}i nel mondiale con {team.points:.0f} punti, e per me "
                           f"la macchina vale il {vale}o posto: {come}.",
                           "bene" if posto <= vale else "male"))
    else:
        fuori.append(_voce(team, "team_principal",
                           f"Non si e' ancora corso. Sulla carta la macchina vale il {vale}o "
                           f"posto della griglia."))
    pista = gs.next_track
    if pista is not None:
        stand = engineering.domain_standing(gs, pista, team)
        if stand:
            forte = min(stand, key=lambda k: stand[k]["vs_media"])
            debole = max(stand, key=lambda k: stand[k]["gap"])
            fuori.append(_voce(
                team, "performance_engineer",
                f"Il punto forte a {pista.name}: {engineering.NOMI_DOMINIO[forte].lower()}, "
                f"{abs(stand[forte]['vs_media']):.2f} s "
                f"{'meglio' if stand[forte]['vs_media'] < 0 else 'peggio'} della media. Il punto "
                f"debole: {engineering.NOMI_DOMINIO[debole].lower()}, a "
                f"{stand[debole]['gap']:.2f} s dai migliori."))
    sa = sorted(team.car.parts, key=lambda k: officina.dati(team, k))
    fuori.append(_voce(team, "technical_director",
                       f"Il pezzo che conosciamo meglio e' {_pezzo(sa[-1])}, quello di cui "
                       f"sappiamo meno e' {_pezzo(sa[0])}. "
                       + (f"Restano {team.dati_grezzi:.1f} weekend di dati da leggere."
                          if team.dati_grezzi >= 0.1 else
                          "I dati raccolti finora li abbiamo letti tutti.")))
    return fuori


def sviluppi(gs, team) -> list:
    from . import development, officina
    fuori = []
    for pr in team.dev_projects:
        sec, largo = officina.previsione(gs, team, pr)
        fuori.append(_voce(
            team, _capo(pr.part),
            f"{pr.label}: siamo a {officina.TAPPE[officina.tappa(pr)].lower()}, "
            + ("arriva alla prossima gara. " if pr.races_left <= 1 else
               f"mancano {pr.races_left} gare. ")
            + f"Dovrebbe valere {abs(sec):.3f} s al giro, piu' o meno {largo:.3f}, e ci "
              f"crediamo al {pr.confidence * 100:.0f}%.",
            "bene" if pr.confidence > 0.6 else "male" if pr.confidence < 0.4 else ""))
    for tr in team.spec_trials[:2]:
        fuori.append(_voce(team, "performance_engineer",
                           f"{tr.label}: la specifica nuova e' in verifica da {tr.races} gare. "
                           + (tr.news or "I cronometri non hanno ancora detto la loro.")))
    if not team.dev_projects:
        fuori.append(_voce(team, "technical_director",
                           "Non c'e' nessun pacchetto aperto. "
                           f"Abbiamo {development.people_busy(team)} persone impegnate: "
                           "il reparto puo' prendersi un lavoro nuovo.", "male"))
    if team.works or team.is_partner:
        q = (intesa.integrazione_di(team) if team.works else None)
        if q is not None:
            fuori.append(_voce(team, "head_of_powertrain",
                               f"Motore e telaio sono integrati al {q * 100:.0f}%. "
                               + ("Lavoriamo come un reparto solo." if q > 0.75 else
                                  "Ci parliamo, ma ognuno disegna ancora per conto suo."
                                  if q > 0.5 else "Cosi' il vantaggio di farseli in casa "
                                                  "non si vede."),
                               "bene" if q > 0.75 else "male" if q < 0.5 else ""))
    return fuori


def problemi(gs, team) -> list:
    """Le cose che non vanno, dalla piu' grave. `cosa` serve alle soluzioni."""
    from . import development, engineering, officina, tavolo
    fuori = []

    def metti(gravita, ruolo, frase, cosa, su=None):
        v = _voce(team, ruolo, frase, "male")
        v.update(gravita=gravita, cosa=cosa, su=su)
        fuori.append(v)

    q = tavolo.aperta(team)
    if q:
        metti(9.0, "technical_director",
              f"{q['nome_a']} e {q['nome_b']} non sono d'accordo, e finche' nessuno decide "
              f"si sta fermi: {tavolo.meta(q)['titolo'].lower()}.", "tavolo")
    for area, r in engineering.priorities(gs, 2, team):
        gap = r["best"] - r["mine"]
        if gap > 6:
            pezzi = [p for p in engineering.AREA_PARTS[area]
                     if not development.standard(gs, p)][:1]
            if pezzi:
                metti(2.0 + gap / 12.0, _capo(pezzi[0]),
                      f"{engineering.AREAS[area]}: siamo {gap:.0f} punti sotto "
                      f"i migliori ({r['best_team']}). Il pezzo da cui partirei e' "
                      f"{_pezzo(pezzi[0])}.", "pezzo", pezzi[0])
    coppie = intesa.coppie(team)
    if coppie:
        a, b, v, _p = min(coppie, key=lambda c: c[2])
        if v < 46:
            metti(5.0 - v / 15.0, "team_principal",
                  f"{a.name} e {b.name} {'non si parlano' if v < 32 else 'fanno fatica'}. "
                  f"Quello che perdiamo li' in mezzo non lo recupera nessuna galleria.",
                  "coppia", (a.id, b.id))
    deboli = [p for p in team.dev_projects if p.confidence < 0.48]
    if deboli:
        pr = min(deboli, key=lambda p: p.confidence)
        metti(3.5, _capo(pr.part),
              f"Sul pacchetto di {_pezzo(pr.part)} ci crediamo solo al "
              f"{pr.confidence * 100:.0f}%. {development.weakest_link(gs, team, pr.part).capitalize()}.",
              "progetto", pr.part)
    if team.dati_grezzi > 1.2:
        metti(2.6, "performance_engineer",
              f"Abbiamo {team.dati_grezzi:.1f} weekend di dati che nessuno ha ancora guardato. "
              f"Sappiamo meno di quello che abbiamo misurato.", "dati")
    rotti = [r for r in (gs.results[-1].order if gs.results else [])
             if r["team"] == team.id and r["status"] == "retired" and r["reason"] != "incidente"]
    if rotti:
        metti(4.0, "chief_mechanic",
              f"Domenica ci siamo fermati per un guasto ({rotti[0]['reason']}). Non puo' "
              f"diventare un'abitudine.", "guasto")
    fuori.sort(key=lambda v: -v["gravita"])
    if not fuori:
        fuori.append(dict(_voce(team, "technical_director",
                                "Niente di grave questa settimana. Succede di rado, "
                                "approfittiamone.", "bene"), gravita=0.0, cosa="", su=None))
    return fuori[:5]


# ------------------------------------------------------------------- le soluzioni
def soluzioni(gs, team) -> list:
    """Quello che si puo' approvare adesso, legato ai problemi appena detti."""
    from . import development, economy, officina, osservazione
    fuori = []

    def metti(sid, ruolo, titolo, frase, costo=0.0, attiva=True, perche=""):
        v = _voce(team, ruolo, frase)
        v.update(id=sid, titolo=titolo, costo=round(costo, 2), attiva=attiva, perche=perche)
        if all(x["id"] != sid for x in fuori):
            fuori.append(v)

    for p in problemi(gs, team):
        cosa, su = p["cosa"], p["su"]
        if cosa == "pezzo" and all(x.part != su for x in team.dev_projects):
            taglia = "medio" if len(gs.tracks) - gs.round >= 3 else "piccolo"
            costo = development.cost_of_upgrade(gs, team, su, taglia)
            guad = officina.attese(gs, team, su, taglia, {"concetto": "equilibrato"})
            sec = development.calendar_gain(gs, team, su, guad["guadagno"])
            occupato = len(team.dev_projects) >= 3
            ok, why = economy.can_afford(team, costo, gs)
            metti(f"pacchetto:{su}:{taglia}", _capo(su),
                  f"Pacchetto {taglia}: {_pezzo(su)}",
                  f"Vale circa {sec:.3f} s al giro, e ci crediamo al "
                  f"{guad['fiducia'] * 100:.0f}%. Il disegno lo facciamo noi.", costo,
                  ok and not occupato and not team.auto_dev,
                  "I banchi sono tutti occupati." if occupato else
                  "Gli aggiornamenti li decide gia' il reparto." if team.auto_dev else why)
        elif cosa == "progetto":
            pr = next((x for x in team.dev_projects if x.part == su), None)
            if pr is not None:
                ok, why = officina.puo_intervenire(gs, team, pr, "prova")
                metti(f"prova:{su}", _capo(su), f"Un'altra prova: {_pezzo(su)}",
                      "Altri giri di galleria prima di costruirlo: ci si fida di piu' di "
                      "quello che si sta facendo.",
                      officina.costo_intervento(pr, "prova"), ok, why)
        elif cosa == "dati":
            su = min(team.car.parts, key=lambda k: officina.dati(team, k))
            metti(f"dati:{su}", "performance_engineer", f"Prima i dati: {_pezzo(su)}",
                  "Gli analisti guardano per primo il pezzo di cui sappiamo meno.",
                  attiva=team.dati_priorita != su, perche="Lo stanno gia' facendo.")
        elif cosa == "coppia":
            a, b = (next((s for s in team.staff if s.id == x), None) for x in su)
            if a is not None and b is not None:
                metti(f"stanza:{a.id}:{b.id}", "team_principal",
                      f"Nella stessa stanza: {a.last} e {b.last}",
                      "Una settimana con le scrivanie vicine, su un problema solo. Non "
                      "diventano amici, ma almeno si parlano.", STANZA,
                      *economy.can_afford(team, STANZA, gs))
        elif cosa == "guasto":
            metti("controlli", "chief_mechanic", "Doppio controllo in officina",
                  "Si smonta e si ricontrolla tutto prima di partire: la prossima gara "
                  "le macchine arrivano piu' in ordine.", 0.5,
                  *economy.can_afford(team, 0.5, gs))
    idee = osservazione.spunti(gs, team)
    if idee:
        s = idee[0]
        altro = gs.teams[s["tid"]]
        metti(f"osserva:{altro.id}", "performance_engineer", f"Occhi sulla {altro.short}",
              f"Il loro pezzo che ci interessa e' {_pezzo(s['part'])}. Mandiamo li' il "
              f"fotografo, e fra qualche gara ne sappiamo abbastanza.",
              attiva=team.osserva_chi != altro.id, perche="Li stiamo gia' seguendo.")
    if gs.round >= len(gs.tracks) * 0.45 and team.next_reg_share < 0.6 and not team.auto_dev:
        metti("futuro", "technical_director", "Piu' gente sulla macchina nuova",
              "Il dieci per cento in piu' del lavoro passa da subito sulla vettura "
              "dell'anno prossimo.")
    return fuori[:6]


def approva(gs, team, sid: str, chi: str = "tu") -> tuple:
    """Si approva una soluzione, e il giorno dopo qualcuno la fa."""
    from . import development, officina
    st = stato(gs, team)
    if len(st["prese"]) >= QUANTE:
        return False, f"Ne avete gia' approvate {QUANTE}: di piu' non si riesce a farne."
    if any(p["id"] == sid for p in st["prese"]):
        return False, "Gia' approvata."
    s = next((x for x in soluzioni(gs, team) if x["id"] == sid), None)
    if s is None:
        return False, "Questa proposta non e' piu' sul tavolo."
    if not s["attiva"]:
        return False, s["perche"] or "Adesso non si puo' fare."
    tipo, *su = sid.split(":")
    msg = s["titolo"] + ": approvato."
    if tipo == "pacchetto":
        part, taglia = su
        dis = officina.consiglia(gs, team, part, taglia)
        focus = development.best_focus(gs, team, part,
                                       development.expected_gain(gs, team, part, taglia))[0]
        ok, msg = development.start_project(gs, team, part, taglia, focus, dis)
        if not ok:
            return False, msg
    elif tipo == "prova":
        pr = next(x for x in team.dev_projects if x.part == su[0])
        ok, msg = officina.intervieni(gs, team, pr, "prova")
        if not ok:
            return False, msg
    elif tipo == "dati":
        team.dati_priorita = su[0]
    elif tipo == "stanza":
        a, b = (next(x for x in team.staff if x.id == k) for k in su)
        team.add_expense("Lavoro in comune fra reparti", s["costo"], in_cap=True,
                         category="sviluppo")
        intesa.sposta(team, a, b, 5.0)
    elif tipo == "controlli":
        team.add_expense("Doppio controllo in officina", s["costo"], in_cap=True,
                         category="sviluppo")
        for p in team.car.parts.values():
            p.condition = min(100.0, p.condition + 0.35 * (100.0 - p.condition))
    elif tipo == "osserva":
        team.osserva_chi = su[0]
    elif tipo == "futuro":
        team.next_reg_share = round(min(0.8, team.next_reg_share + 0.10), 3)
    st["prese"].append({"id": sid, "titolo": s["titolo"], "chi": chi})
    verbale = next((v for v in st["verbali"] if v["gara"] == gs.round
                    and v["stagione"] == gs.season), None)
    if verbale is None:
        verbale = {"gara": gs.round, "stagione": gs.season, "prese": [],
                   "problema": problemi(gs, team)[0]["frase"]}
        st["verbali"] = (st["verbali"] + [verbale])[-VERBALI:]
    verbale["prese"].append(s["titolo"])
    return True, msg


# ------------------------------------------------------------------------ il futuro
def futuro(gs, team) -> list:
    from . import development, nextcar
    fuori = []
    q = development.quote_sviluppo(gs, team)
    atteso = nextcar.expected_gain(gs, team)
    fuori.append(_voce(
        team, "technical_director",
        f"Sulla vettura dell'anno prossimo ci lavora il {q['anno'] * 100:.0f}% del reparto. "
        + (f"Con quello che abbiamo gia' fatto partirebbe {atteso:+.1f} punti piu' avanti."
           if atteso > 0.05 else "Per ora e' un foglio quasi bianco."),
        "bene" if atteso > 1.0 else ""))
    era = development.next_era(gs)
    if era is not None:
        manca = development.seasons_to_reset(gs)
        fuori.append(_voce(team, "chief_designer",
                           f"C'e' un regolamento nuovo in arrivo fra {manca} stagioni: "
                           f"{era.get('label', 'ciclo nuovo').lower()}. Chi comincia prima "
                           f"arriva con il concetto gia' provato."))
    scadono = [s for s in team.staff if s.contract_until <= gs.season
               and s.role in intesa.NOMI_RUOLO]
    if scadono:
        fuori.append(_voce(team, "team_principal",
                           f"A fine anno scade il contratto di {scadono[0].name}"
                           + (f" e di altri {len(scadono) - 1}" if len(scadono) > 1 else "")
                           + ". Se se ne va, si porta via anche l'intesa con gli altri.",
                           "male"))
    gare = len(gs.tracks) - gs.round
    fuori.append(_voce(
        team, "team_principal",
        f"Mancano {gare} gare. " + (
            "C'e' tempo per un pacchetto grande, se parte adesso." if gare >= 9 else
            "C'e' ancora posto per un pacchetto medio, poi si pensa all'anno prossimo."
            if gare >= 4 else "Quello che si comincia adesso va sulla macchina nuova.")))
    return fuori


def leggi(gs, team, punto: str) -> list:
    return {"situazione": situazione, "sviluppi": sviluppi, "problemi": problemi,
            "soluzioni": soluzioni, "futuro": futuro}[punto](gs, team)


def lunedi(gs) -> list:
    """Le riunioni che chi gioca non guida: due persone nella stessa stanza,
    quando serve e quando i soldi ci sono."""
    from . import economy, ruoli
    msgs = []
    if gs.round >= len(gs.tracks):
        return msgs
    for team in gs.teams.values():
        if team.is_player and ruoli.decide(gs, "tavolo") \
                and not (team.tavolo_auto or team.auto_dev):
            continue
        coppie = intesa.coppie(team)
        if not coppie or economy.room_left(gs, team) < 4.0:
            continue
        a, b, v, _p = min(coppie, key=lambda c: c[2])
        if v >= 40:
            continue
        if team.is_player:
            ok, m = approva(gs, team, f"stanza:{a.id}:{b.id}", "team principal")
            if ok:
                msgs.append("Riunione tecnica. " + m)
            continue
        team.add_expense("Lavoro in comune fra reparti", STANZA, in_cap=True,
                         category="sviluppo")
        intesa.sposta(team, a, b, 5.0)
    return msgs
