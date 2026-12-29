"""La settimana fra una gara e l'altra: l'agenda, e quello che capita.

Il lunedi' si sa cosa c'e' da fare fino al giovedi', quando si parte. Tre mezze
giornate le decide chi guida: cosa provare in galleria, a chi dare il simulatore,
cosa far fare ai meccanici. In mezzo capita quello che capita in una squadra
vera: uno sponsor che vuole un pilota a cena, una partita di carbonio venuta
male, i cassoni fermi in aeroporto, un tecnico che ha ricevuto una telefonata.
Da una a tre cose per settimana, ognuna con la sua scadenza.

Se la scadenza passa decide chi ne risponde, con la testa che ha. E' anche
quello che succede sempre in delega, e nelle squadre del computer: stessi casi,
stesse conseguenze. Gli effetti sono piccoli di proposito, perche' una settimana
non fa un campionato; venti si'.
"""
from __future__ import annotations

import random
import zlib

from .. import config as C
from . import intesa

GIORNI = ("lunedi'", "martedi'", "mercoledi'", "giovedi'")
PARTITI = len(GIORNI)        # da qui in poi si e' in pista
STORIA = 14
QUANTI = ((1, 45), (2, 40), (3, 15))
SOSTE_PEGGIO = -5.0          # oltre, non e' una settimana storta: e' un altro mestiere

# Le tre mezze giornate da assegnare: (giorno, chi se ne occupa, titolo, scelte)
SESSIONI = {
    "galleria": (1, "head_of_aero", "Galleria del vento", (
        ("pacchetto", "Il pacchetto in arrivo", "piu' fiducia nel pezzo"),
        ("dati", "Confronto coi dati di gara", "si impara dove siamo indietro"),
        ("taratura", "Taratura degli strumenti", "galleria e pista piu' vicine"))),
    "simulatore": (2, "performance_engineer", "Simulatore", (
        ("titolari", "I titolari, sulla pista di domenica", "assetto di partenza migliore"),
        ("riserva", "La riserva, su tutto l'anno", "cresce, e ci aiuta sui dati"),
        ("pacchetto", "Il pezzo nuovo, provato prima", "piu' fiducia nel pezzo"))),
    "box": (2, "chief_mechanic", "Meccanici", (
        ("soste", "Prove di sosta", "soste migliori domenica"),
        ("riposo", "Mezza giornata libera", "gente piu' serena"),
        ("ricambi", "Una mano in fabbrica", "l'esemplare che manca esce prima"))),
}


def _dado(*cose) -> random.Random:
    return random.Random(zlib.crc32("|".join(str(c) for c in cose).encode()))


def _fra(v, a, b):
    return max(a, min(b, v))


def _morale(persone, quanto) -> None:
    for p in persone:
        p.morale = _fra(p.morale + quanto, 15.0, 100.0)


def _titolari(gs, team) -> list:
    return [gs.drivers[i] for i in team.drivers if i in gs.drivers]


def _soste(team, quanto) -> None:
    s = team.settimana
    s["soste"] = round(_fra(s["soste"] + quanto, SOSTE_PEGGIO, 2.0), 2)


def _progetto(team):
    """Il pacchetto aperto di cui ci si fida meno."""
    return min(team.dev_projects, key=lambda p: p.confidence, default=None)


def _fiducia(p, quanto) -> None:
    p.confidence = round(_fra(p.confidence + quanto, 0.05, 0.97), 4)


def _spesa(team, cosa, quanto, cap=True, cat="gara") -> None:
    if quanto:
        team.add_expense(cosa, quanto, in_cap=cap, category=cat)


# ==================================================================== i casi
# Ogni caso sa quando puo' capitare, cosa racconta, che strade ci sono, cosa
# consiglia chi ne risponde, e cosa succede. Le strade sono (chiave, nome, cosa
# ci si aspetta, costo): quello che non si puo' sapere prima e' scritto.
class Caso:
    area = "tavolo"          # di chi e' la decisione, come nelle pagine di ruoli
    ruolo = "team_principal"
    tema = "squadra"
    giorno, scade = 0, 1
    peso = 1.0
    cap = True
    fisso = False            # vero se quando nasce capita di sicuro, e non a sorte


class Cena(Caso):
    area, ruolo, tema, giorno, scade = "finance", "financial_director", "sponsor", 0, 1

    @staticmethod
    def nasce(gs, t, r):
        from . import sponsors
        if not t.deals or not _titolari(gs, t):
            return None
        deal = r.choice(t.deals)
        d = max(_titolari(gs, t), key=lambda x: x.marketability + r.uniform(0, 25))
        return {"sponsor": sponsors._name(gs, deal), "pilota": d.id,
                "soldi": round(_fra(.08 + deal.value * .012, .12, .60), 2)}

    @staticmethod
    def testo(gs, t, d):
        n = gs.drivers[d["pilota"]].name if d["pilota"] in gs.drivers else "il pilota"
        return (f"{d['sponsor']} vuole {n} a cena",
                f"Martedi' sera, duecento invitati e un discorso. Per lo sponsor vale. {n} "
                f"pero' il giorno dopo e' al simulatore, e ci arriva stanco.")

    @staticmethod
    def scelte(gs, t, d):
        return [("si", "Ci va il pilota", f"+{d['soldi']:.2f} M$, ma arriva stanco", 0),
                ("tp", "Ci vai tu al suo posto" if t.is_player else "Ci va il capo",
                 f"+{d['soldi'] * .45:.2f} M$, il pilota riposa", 0),
                ("no", "Questa settimana no", "il pilota ringrazia, lo sponsor meno", 0)]

    @staticmethod
    def consiglio(gs, t, d):
        p = gs.drivers.get(d["pilota"])
        if p is not None and p.confidence < 55:
            return "tp", "il pilota ha bisogno di pensare solo a guidare"
        return "si", "quei soldi servono, e una cena non ha mai rallentato nessuno"

    @staticmethod
    def fai(gs, t, d, k, r):
        p = gs.drivers.get(d["pilota"])
        soldi = {"si": 1.0, "tp": .45, "no": 0.0}[k] * d["soldi"]
        if soldi:
            t.add_income(f"Serata con {d['sponsor']}", round(soldi, 2), "sponsor")
        if p is not None:
            p.confidence = _fra(p.confidence + (-1.8 if k == "si" else .4), 10, 99)
            _morale([p], 1.5 if k == "no" else 0)
        if k == "no":
            t.reputation = _fra(t.reputation - .10, 1, 100)
        return {"si": f"Serata riuscita: {soldi:.2f} M$ in piu'.",
                "tp": f"Lo sponsor si aspettava altro, ma ha pagato {soldi:.2f} M$.",
                "no": "Lo sponsor ci e' rimasto male, il pilota no."}[k]


class Notte(Caso):
    ruolo, tema, giorno, scade, peso = "chief_mechanic", "fabbrica", 1, 3, 2.2

    @staticmethod
    def nasce(gs, t, r):
        k = next((k for k in (t.kits or []) if k.ready < 2), None)
        return {"kit": k.label, "costo": .20 if k.size != "grande" else .35} if k else None

    @staticmethod
    def testo(gs, t, d):
        return ("Un esemplare solo, due macchine",
                f"{d['kit']}: ne abbiamo uno. Con due notti di fabbrica il secondo parte "
                f"insieme ai cassoni, ma chi lo monta sono gli stessi che domenica fanno "
                f"le soste.")

    @staticmethod
    def scelte(gs, t, d):
        return [("notte", "Si lavora di notte", "due macchine uguali, meccanici stanchi",
                 d["costo"]),
                ("aspetta", "Si aspetta la prossima", "corre una macchina sola col pezzo", 0)]

    @staticmethod
    def consiglio(gs, t, d):
        if t.pit_strength < 62:
            return "aspetta", "la squadra ai box fa gia' fatica cosi'"
        return "notte", "un pezzo in magazzino non fa un decimo"

    @staticmethod
    def fai(gs, t, d, k, r):
        kit = next((x for x in (t.kits or []) if x.label == d["kit"] and x.ready < 2), None)
        if k == "aspetta" or kit is None:
            return "Il secondo esemplare arriva coi suoi tempi."
        kit.ready += 1
        kit.round_ready = gs.round
        _soste(t, -1.5)
        if not t.is_player or t.auto_dev:
            from . import kits
            kits.ai_fit(gs, t)
        return "Il secondo esemplare e' pronto: si puo' montare su tutte e due."


class Telefonata(Caso):
    area, ruolo, tema, giorno, scade = "staff", "team_principal", "persone", 0, 3
    peso = .6

    @staticmethod
    def nasce(gs, t, r):
        voci = [s for s in t.staff if s.role in intesa.NOMI_RUOLO
                and s.role != "team_principal"]
        altri = [x for x in gs.teams.values() if x is not t]
        if not voci or not altri:
            return None
        s = max(voci, key=lambda s: (100 - s.morale) * .6 + max(
            s.aero, s.mechanical, s.development, s.reliability, s.strategy) * .5
            + r.uniform(0, 22))
        return {"chi": s.id, "nome": s.name, "da": r.choice(altri).short,
                "ruolo": intesa.NOMI_RUOLO[s.role].lower()}

    @staticmethod
    def testo(gs, t, d):
        return (f"{d['nome']} ha ricevuto una telefonata",
                f"La {d['da']} ha chiesto a {d['nome']} ({d['ruolo']}) se si trova bene qui. "
                f"Ce lo dice in faccia, ed e' gia' un buon segno. Vuole sapere quanto ci "
                f"teniamo.")

    @staticmethod
    def _lui(t, d):
        return next((s for s in t.staff if s.id == d["chi"]), None)

    @staticmethod
    def scelte(gs, t, d):
        s = Telefonata._lui(t, d)
        su = round((s.salary if s else 1.0) * .12, 2)
        return [("aumento", "Un aumento", f"+{su:.2f} M$ l'anno, e resta volentieri", 0),
                ("parla", "Una chiacchierata", "dipende da quanto si fida di chi guida", 0),
                ("libero", "Che faccia come crede", "non costa niente, e si offende", 0)]

    @staticmethod
    def consiglio(gs, t, d):
        s = Telefonata._lui(t, d)
        if s is not None and s.morale < 55:
            return "aumento", "era gia' scontento, e a parole non lo si teneva"
        return "parla", "non chiedeva soldi, chiedeva di contare qualcosa"

    @staticmethod
    def fai(gs, t, d, k, r):
        s = Telefonata._lui(t, d)
        if s is None:
            return "Non lavora piu' qui: la questione si e' chiusa da sola."
        if k == "aumento":
            s.salary = round(s.salary * 1.12, 2)
            _morale([s], 9)
            return f"{s.name} resta, e lo dice anche in giro."
        if k == "parla":
            bene = r.random() < .30 + .55 * t.autorita / 100.0
            _morale([s], 5 if bene else -5)
            return (f"{s.name} e' uscito convinto: voleva solo essere ascoltato." if bene else
                    f"{s.name} ha ascoltato, ma non ha detto di si'.")
        _morale([s], -9)
        return f"{s.name} ha capito quanto conta. Il morale ne risente."


class Conti(Caso):
    area, ruolo, tema, giorno, scade = "finance", "financial_director", "regole", 1, 3
    cap, peso = False, .7

    @staticmethod
    def nasce(gs, t, r):
        return {"multa": round(r.uniform(.5, 1.1), 2)} if gs.round >= 3 else None

    @staticmethod
    def testo(gs, t, d):
        return ("La FIA vuole vedere i conti",
                "Controllo a campione sul tetto di spesa: tre anni di fatture entro "
                "giovedi'. Di solito si trova qualcosa di scritto nella colonna sbagliata.")

    @staticmethod
    def scelte(gs, t, d):
        p = Conti._rischio(t)
        return [("fuori", "Revisori esterni", "tutto in ordine, senza sorprese", .30),
                ("casa", "Ci pensa la contabilita'",
                 f"{'poco rischio' if p < .2 else 'qualche rischio' if p < .4 else 'rischio alto'}"
                 f" di una multa da {d['multa']:.1f} M$", 0)]

    @staticmethod
    def _rischio(t):
        return _fra(.75 - .0085 * t.finance_strength, .05, .55)

    @staticmethod
    def consiglio(gs, t, d):
        if Conti._rischio(t) * d["multa"] > .24:
            return "fuori", "i nostri conti non li avrei fatti vedere cosi'"
        return "casa", "i conti sono in ordine, pagare qualcuno per dircelo non serve"

    @staticmethod
    def fai(gs, t, d, k, r):
        if k == "casa" and r.random() < Conti._rischio(t):
            _spesa(t, "Sanzione FIA sui rendiconti", d["multa"], False, "sanzioni")
            return f"Due fatture nella colonna sbagliata: multa di {d['multa']:.1f} M$."
        return "Conti a posto, ispezione chiusa."


class PilotaGiu(Caso):
    ruolo, tema, giorno, scade, peso = "race_engineer", "piloti", 0, 2, 1.8

    @staticmethod
    def nasce(gs, t, r):
        giu = [d for d in _titolari(gs, t) if d.confidence < 56 or d.morale < 52]
        return {"pilota": min(giu, key=lambda d: d.confidence + d.morale).id} if giu else None

    @staticmethod
    def testo(gs, t, d):
        p = gs.drivers.get(d["pilota"])
        n = p.name if p else "Il pilota"
        return (f"{n} non si fida della macchina",
                f"Il suo ingegnere lo sente alla radio e lo vede nei dati: {n} frena prima "
                f"degli altri e non sa spiegare perche'. Cosa ne facciamo questa settimana?")

    @staticmethod
    def scelte(gs, t, d):
        return [("sim", "Una giornata tutta sua al simulatore", "ritrova fiducia, di sicuro",
                 .15),
                ("parla", "A cena col suo ingegnere", "con alcuni funziona meglio, con altri no",
                 0),
                ("nulla", "Lasciarlo in pace", "si riprende da solo, o affonda", 0)]

    @staticmethod
    def consiglio(gs, t, d):
        p = gs.drivers.get(d["pilota"])
        if p is not None and p.feedback > 82:
            return "parla", "quello che gli da' fastidio lo sa dire, basta ascoltarlo"
        return "sim", "gli servono giri, non discorsi"

    @staticmethod
    def fai(gs, t, d, k, r):
        p = gs.drivers.get(d["pilota"])
        if p is None:
            return "Il pilota non corre piu' con noi."
        su = {"sim": r.uniform(3, 5), "nulla": r.choice((3.0, -4.0)),
              "parla": 7.0 if r.random() < .30 + .5 * p.feedback / 100 else -1.5}[k]
        p.confidence = _fra(p.confidence + su, 10, 99)
        _morale([p], su * .6)
        return (f"{p.name} sta meglio: domenica si dovrebbe vedere." if su > 0 else
                f"{p.name} e' ancora li' con i suoi dubbi.")


class Stampa(Caso):
    ruolo, tema, giorno, scade = "team_principal", "stampa", 0, 1

    @staticmethod
    def nasce(gs, t, r):
        if gs.round < 2 or not gs.results:
            return None
        ordine = sorted(gs.teams.values(), key=lambda x: -x.car.rating)
        return {"male": gs.position_of(t.id) > ordine.index(t) + 1}

    @staticmethod
    def testo(gs, t, d):
        if d["male"]:
            return ("I giornali cercano un colpevole",
                    "Raccogliamo meno di quello che vale la macchina e in sala stampa se ne "
                    "sono accorti. La domanda e' sempre quella: e' la macchina o sono i "
                    "piloti?")
        return ("Tutti ci fanno i complimenti",
                "Stiamo andando meglio del previsto, e adesso i giornali chiedono dove "
                "arriviamo. Quello che si dice oggi ce lo rileggono fra due mesi.")

    @staticmethod
    def scelte(gs, t, d):
        if d["male"]:
            return [("tecnici", "Si difendono i tecnici", "la fabbrica ringrazia, i piloti no", 0),
                    ("piloti", "Si difendono i piloti", "i piloti ringraziano, la fabbrica no", 0),
                    ("zitti", "Nessun commento", "non cambia niente, per nessuno", 0)]
        return [("alto", "Puntiamo in alto", "carica tutti, e pesa se va male", 0),
                ("calma", "Piedi per terra", "meno pressione sui piloti", 0)]

    @staticmethod
    def consiglio(gs, t, d):
        if not d["male"]:
            return ("alto", "la gente voleva sentirselo dire") if t.reputation > 70 else (
                "calma", "le promesse le fanno gli altri")
        pil = _titolari(gs, t)
        giu = sum(p.morale for p in pil) / max(1, len(pil)) < 62
        return ("piloti", "in macchina ci vanno loro") if giu else (
            "zitti", "dare un nome in pasto ai giornali non ha mai fatto andare piu' forte")

    @staticmethod
    def fai(gs, t, d, k, r):
        pil, tec = _titolari(gs, t), t.staff
        if k in ("tecnici", "piloti"):
            _morale(tec, 2 if k == "tecnici" else -1.5)
            _morale(pil, -4 if k == "tecnici" else 4)
            return "L'hanno letto tutti, in fabbrica e nel motorhome."
        if k == "alto":
            _morale(pil + tec, 2)
            d["attesa"], d["posto"] = 3, gs.position_of(t.id)
            return "Titoli a tutta pagina. Fra tre gare ce ne chiedono conto."
        if k == "calma":
            for p in pil:
                p.confidence = _fra(p.confidence + 1.0, 10, 99)
            return "Nessun titolo, e una domenica piu' tranquilla."
        return "Il giorno dopo parlavano gia' d'altro."

    @staticmethod
    def poi(gs, t, d, r):
        if gs.position_of(t.id) <= d["posto"]:
            t.reputation = _fra(t.reputation + .3, 1, 100)
            return "Avevamo promesso in grande, e abbiamo mantenuto."
        _morale(_titolari(gs, t) + t.staff, -3)
        return "I giornali hanno tirato fuori la promessa di tre gare fa."


class Cassoni(Caso):
    ruolo, tema, giorno, scade = "chief_mechanic", "logistica", 2, 3

    @staticmethod
    def nasce(gs, t, r):
        return {"costo": round(.55 - .003 * float(t.facilities.get("logistics", 60.0)), 2)}

    @staticmethod
    def testo(gs, t, d):
        pista = gs.next_track
        return ("I cassoni sono fermi in aeroporto",
                f"Meta' del garage doveva essere gia' a {pista.name if pista else 'destinazione'}"
                f", e invece e' su una pista di smistamento. Se arriva venerdi' mattina si "
                f"monta di corsa e le libere cominciano a meta'.")

    @staticmethod
    def _rischio(t):
        return _fra(.75 - .005 * float(t.facilities.get("logistics", 60.0)), .15, .6)

    @staticmethod
    def scelte(gs, t, d):
        return [("charter", "Un volo a parte", "tutto arriva giovedi'", d["costo"]),
                ("aspetta", "Si aspetta",
                 f"{'una volta su tre' if Cassoni._rischio(t) < .4 else 'una volta su due'} "
                 f"si arriva impreparati", 0)]

    @staticmethod
    def consiglio(gs, t, d):
        if Cassoni._rischio(t) > .38 and t.cash > 12:
            return "charter", "un venerdi' buttato costa piu' di un aereo"
        return "aspetta", "di solito si sbloccano da soli"

    @staticmethod
    def fai(gs, t, d, k, r):
        if k == "charter":
            return "Il garage e' montato giovedi' sera, come sempre."
        if r.random() < Cassoni._rischio(t):
            _soste(t, -2.0)
            _assetto(gs, t, r, -5.0)
            return "Arrivati venerdi' all'alba: si parte con meno certezze."
        return "Sbloccati nella notte: non se n'e' accorto nessuno."


class Influenza(Caso):
    ruolo, tema, giorno, scade, peso = "chief_mechanic", "ai box", 2, 3, .8

    @staticmethod
    def nasce(gs, t, r):
        return {"quanti": r.randint(3, 6)}

    @staticmethod
    def testo(gs, t, d):
        return (f"Febbre per {d['quanti']} meccanici",
                "Sono quelli delle soste. Possono salire sull'aereo e stringere i denti, o "
                "lasciamo il posto a chi in gara non ha mai cambiato una gomma.")

    @staticmethod
    def scelte(gs, t, d):
        return [("denti", "Partono lo stesso", "o va tutto bene, o si ammalano in dieci", 0),
                ("fabbrica", "Gente dalla fabbrica", "soste un po' piu' lente", .12),
                ("riserve", "Tocca alle riserve", "soste piu' lente, ma imparano", 0)]

    @staticmethod
    def consiglio(gs, t, d):
        return ("fabbrica", "li abbiamo allenati apposta") if t.cash > 8 else (
            "riserve", "prima o poi devono cominciare anche loro")

    @staticmethod
    def fai(gs, t, d, k, r):
        if k == "denti":
            male = r.random() < .45
            _soste(t, -4.0 if male else 0.0)
            return ("Venerdi' avevano la febbre in dieci." if male else
                    "Stavano gia' meglio sull'aereo.")
        _soste(t, -1.0 if k == "fabbrica" else -2.2)
        if k == "riserve":
            cm = t.role("chief_mechanic")
            if cm is not None:
                cm.reliability = min(99.0, cm.reliability + .15)
        return "Ai box ci sara' qualche faccia nuova."


class Carbonio(Caso):
    ruolo, tema, giorno, scade, peso = "chief_designer", "fabbrica", 1, 2, 1.6

    @staticmethod
    def nasce(gs, t, r):
        p = _progetto(t)
        return {"part": p.part, "label": C.CAR_PARTS[p.part]["label"].lower()} if p else None

    @staticmethod
    def testo(gs, t, d):
        return ("Una partita di carbonio venuta male",
                f"Il controllo ha trovato bolle nelle pelli destinate a: {d['label']}. "
                f"Potrebbe non essere niente. Rifarle costa, e il calendario non aspetta.")

    @staticmethod
    def scelte(gs, t, d):
        return [("rifai", "Si rifanno", "nessun rischio", .35),
                ("usa", "Si usano", "se cede, il pezzo rende meno del previsto", 0),
                ("rinvia", "Si controllano una per una", "una gara in piu', pezzo piu' sicuro", 0)]

    @staticmethod
    def consiglio(gs, t, d):
        if t.cash > 10:
            return "rifai", "un pezzo che si rompe lo paghi due volte"
        return "rinvia", "meglio una gara dopo che un pezzo di cui non ci si fida"

    @staticmethod
    def fai(gs, t, d, k, r):
        p = next((x for x in t.dev_projects if x.part == d["part"]), None)
        if p is None:
            return "Il pacchetto era gia' chiuso."
        if k == "usa":
            male = r.random() < _fra(.85 - .007 * t._fac("factory"), .12, .6)
            _fiducia(p, -.07 if male else 0)
            return ("Due pannelli si sono aperti al banco." if male else
                    "Hanno tenuto: non era niente.")
        if k == "rinvia":
            p.races_left += 1
            p.gare_totali = (p.gare_totali or p.races_left) + 1
            _fiducia(p, .04)
            return "Una gara in piu', e nessun dubbio."
        return "Rifatte in tempo."


class Compagni(Caso):
    ruolo, tema, giorno, scade, peso = "team_principal", "piloti", 0, 2, 2.5

    @staticmethod
    def nasce(gs, t, r):
        pil = _titolari(gs, t)
        if len(pil) < 2 or max(p.attrito_compagno for p in pil) < 40:
            return None
        pil.sort(key=lambda p: -p.points)
        return {"primo": pil[0].id, "secondo": pil[1].id}

    @staticmethod
    def _due(gs, d):
        return gs.drivers.get(d["primo"]), gs.drivers.get(d["secondo"])

    @staticmethod
    def testo(gs, t, d):
        a, b = Compagni._due(gs, d)
        return ("Nel motorhome non si salutano",
                f"Fra {a.last if a else 'uno'} e {b.last if b else 'chi gli sta accanto'} non va, "
                f"e gli ingegneri hanno smesso di scambiarsi i dati. Prima di domenica "
                f"qualcuno deve dire come si corre.")

    @staticmethod
    def scelte(gs, t, d):
        a, _b = Compagni._due(gs, d)
        return [("regole", "Regole scritte per tutti e due", "si calmano un po'", 0),
                ("primo", f"Priorita' a {a.last if a else 'chi sta davanti'}",
                 "finisce la guerra, e l'altro se la lega al dito", 0),
                ("liberi", "Che corrano", "resta tutto com'e'", 0)]

    @staticmethod
    def consiglio(gs, t, d):
        a, b = Compagni._due(gs, d)
        if a and b and a.points > b.points * 2 + 40:
            return "primo", "uno dei due si gioca qualcosa, l'altro no"
        return "regole", "finche' e' scritto, nessuno puo' dire di non saperlo"

    @staticmethod
    def fai(gs, t, d, k, r):
        a, b = Compagni._due(gs, d)
        if a is None or b is None:
            return "Uno dei due non corre piu' qui."
        giu = {"regole": 10.0, "primo": 25.0, "liberi": 0.0}[k]
        for p in (a, b):
            p.attrito_compagno = max(0.0, p.attrito_compagno - giu)
        if k == "primo":
            _morale([a], 3)
            _morale([b], -9)
        return {"regole": "Hanno firmato tutti e due. Vediamo quanto dura.",
                "primo": f"{b.name} ha detto che ha capito. Non sembrava.",
                "liberi": "Domenica decidono loro, in pista."}[k]


class Turni(Caso):
    ruolo, tema, giorno, scade = "team_principal", "persone", 0, 1

    @staticmethod
    def nasce(gs, t, r):
        return {"gare": gs.round} if gs.round >= 5 else None

    @staticmethod
    def testo(gs, t, d):
        return ("In fabbrica sono stanchi",
                f"Dopo {d['gare']} gare, in fabbrica i sabati lavorati non si contano piu'. "
                f"I capi reparto chiedono di fermarsi due giorni. I lavori aperti, intanto, "
                f"aspettano.")

    @staticmethod
    def scelte(gs, t, d):
        return [("liberi", "Due giorni liberi", "morale su, meno dati letti", 0),
                ("turni", "Turni in piu', pagati", "morale su, e il lavoro va avanti", .30),
                ("avanti", "Si tiene duro", "piu' dati letti, morale giu'", 0)]

    @staticmethod
    def consiglio(gs, t, d):
        m = sum(s.morale for s in t.staff) / max(1, len(t.staff))
        if m < 60:
            return "liberi", "gente cosi' stanca fa errori, e gli errori vanno in pista"
        return ("turni", "si puo' fare senza fermarsi") if t.cash > 15 else (
            "avanti", "ci si riposa ad agosto")

    @staticmethod
    def fai(gs, t, d, k, r):
        _morale(t.staff, {"liberi": 4, "turni": 2.5, "avanti": -3}[k])
        if k != "turni":
            t.dati_grezzi = max(0.0, float(t.dati_grezzi) + (.25 if k == "liberi" else -.25))
        return {"liberi": "Lunedi' sono tornati con un'altra faccia.",
                "turni": "Nessuno si e' fermato, e nessuno si lamenta.",
                "avanti": "Il lavoro e' andato avanti. Il resto si vedra'."}[k]


class Reclamo(Caso):
    ruolo, tema, giorno, scade, peso = "technical_director", "regole", 1, 3, .8

    @staticmethod
    def nasce(gs, t, r):
        if gs.round < 3:
            return None
        voci = []
        for x in gs.teams.values():
            for k in ("front_wing", "rear_wing", "floor"):
                if x is not t and x.car.parts[k].perf > t.car.parts[k].perf + 2.5:
                    voci.append((x.id, k))
        if not voci:
            return None
        tid, part = r.choice(voci)
        return {"tid": tid, "part": part, "vero": r.random() < .28}

    @staticmethod
    def testo(gs, t, d):
        x = gs.teams[d["tid"]]
        return (f"Quel pezzo della {x.short} si muove",
                f"Abbiamo le foto: {C.CAR_PARTS[d['part']]['label'].lower()} della {x.short}, in "
                f"rettilineo, sembra flettere piu' del consentito. Possiamo chiedere alla FIA "
                f"di guardarci dentro.")

    @staticmethod
    def scelte(gs, t, d):
        x = gs.teams[d["tid"]]
        return [("chiedi", "Si chiede un controllo",
                 "se hanno torto lo rifanno; se no, brutta figura", 0),
                ("studia", "Si studia com'e' fatto", f"impariamo qualcosa sulla {x.short}", 0),
                ("nulla", "Si lascia perdere", "nessuna conseguenza", 0)]

    @staticmethod
    def consiglio(gs, t, d):
        return "studia", "se funziona ed e' legale ci serve sapere perche'"

    @staticmethod
    def fai(gs, t, d, k, r):
        x = gs.teams[d["tid"]]
        if k == "chiedi":
            if d["vero"]:
                p = x.car.parts[d["part"]]
                p.perf = max(40.0, p.perf - .8)
                return f"La FIA ci ha dato ragione: la {x.short} deve irrigidire il pezzo."
            t.reputation = _fra(t.reputation - .25, 1, 100)
            return f"Il pezzo e' regolare. La {x.short} non se lo dimentica."
        if k == "studia":
            o = dict(t.osservati or {})
            o[x.id] = round(min(1.0, float(o.get(x.id, 0.0)) + .06), 4)
            t.osservati = o
            return f"Le foto sono sul tavolo dell'aerodinamica: ne sappiamo di piu' sulla {x.short}."
        return "Avevamo altro da fare."


class Riserva(Caso):
    ruolo, tema, giorno, scade = "head_of_scouting", "piloti", 1, 2

    @staticmethod
    def nasce(gs, t, r):
        voci = [gs.drivers[i] for i in t.reserves if i in gs.drivers]
        return {"pilota": r.choice(voci).id} if voci and _titolari(gs, t) else None

    @staticmethod
    def testo(gs, t, d):
        p = gs.drivers.get(d["pilota"])
        n = p.name if p else "La riserva"
        return (f"{n} chiede spazio",
                f"{n} viaggia con noi tutto l'anno e in macchina ci sale poco. Chiede di fare "
                f"mercoledi' il lavoro di preparazione al posto di un titolare.")

    @staticmethod
    def scelte(gs, t, d):
        return [("si", "Va bene, tocca a chi aspetta", "cresce; i titolari girano meno", 0),
                ("no", "Prima i titolari", "ci resta male", 0)]

    @staticmethod
    def consiglio(gs, t, d):
        p = gs.drivers.get(d["pilota"])
        if p is not None and p.potential - p.overall > 5:
            return "si", "fra due anni ci serve pronto"
        return "no", "domenica corrono gli altri due"

    @staticmethod
    def fai(gs, t, d, k, r):
        from . import testing
        p = gs.drivers.get(d["pilota"])
        if p is None:
            return "Non e' piu' con noi."
        if k == "si":
            testing._cresci(gs, p, 1)
            _morale([p], 7)
            for x in _titolari(gs, t):
                x.confidence = _fra(x.confidence - .8, 10, 99)
            return f"{p.name} ha fatto un lavoro pulito, e i titolari se ne sono accorti."
        _morale([p], -6)
        return f"{p.name} ha detto che capisce."


class Troupe(Caso):
    area, ruolo, tema, giorno, scade, peso = ("finance", "team_principal", "stampa", 0, 2, .7)

    @staticmethod
    def nasce(gs, t, r):
        return {"soldi": round(.15 + .0025 * t.reputation, 2)}

    @staticmethod
    def testo(gs, t, d):
        return ("Una troupe per il documentario",
                "Vogliono stare in sede tre giorni e girare anche dentro le riunioni. Pagano, "
                "e ci vedono in tutto il mondo. Ma con una telecamera nella stanza nessuno "
                "dice quello che pensa.")

    @staticmethod
    def scelte(gs, t, d):
        return [("tutto", "Porte aperte", f"+{d['soldi']:.2f} M$ e notorieta', meno sincerita'", 0),
                ("poco", "Solo in pista", f"+{d['soldi'] * .4:.2f} M$, nessun fastidio", 0),
                ("no", "Non quest'anno", "si lavora in pace", 0)]

    @staticmethod
    def consiglio(gs, t, d):
        return ("tutto", "per farsi conoscere non c'e' di meglio") if t.reputation < 55 else (
            "poco", "una via di mezzo che non disturba nessuno")

    @staticmethod
    def fai(gs, t, d, k, r):
        soldi = round(d["soldi"] * {"tutto": 1, "poco": .4, "no": 0}[k], 2)
        if soldi:
            t.add_income("Diritti documentario", soldi, "sponsor")
        if k == "tutto":
            t.reputation = _fra(t.reputation + .25, 1, 100)
            for a, b, _v, _p in intesa.coppie(t):
                intesa.sposta(t, a, b, -.8)
        return {"tutto": "La puntata su di noi l'hanno vista tutti.",
                "poco": "Due interviste e un giro del garage.",
                "no": "Sono andati da qualcun altro."}[k]


class Elettrica(Caso):
    area, ruolo, tema, giorno, scade = "finance", "technical_director", "Formula E", 1, 3
    peso = 1.3

    @staticmethod
    def nasce(gs, t, r):
        return {"x": 1} if t.fe_nome and t.fe_livello > 0 else None

    @staticmethod
    def testo(gs, t, d):
        return ("Dalla Formula E chiedono una mano",
                f"Alla {t.fe_nome} il software dell'energia fa i capricci. Gli servono due dei "
                f"nostri per una settimana, e sono i due che stanno sul pacchetto nuovo.")

    @staticmethod
    def scelte(gs, t, d):
        return [("manda", "Si mandano", "il programma elettrico cresce, il pacchetto meno", 0),
                ("fuori", "Si pagano consulenti", "cresce un po' meno, il pacchetto resta", .25),
                ("no", "Si arrangino", "resta tutto com'e'", 0)]

    @staticmethod
    def consiglio(gs, t, d):
        return ("no", "la Formula 1 viene prima") if t.dev_projects and t.cash < 10 else (
            "fuori", "costa poco e non si ferma nessuno")

    @staticmethod
    def fai(gs, t, d, k, r):
        t.fe_livello = round(t.fe_livello + {"manda": .30, "fuori": .18, "no": 0}[k], 2)
        p = _progetto(t)
        if k == "manda" and p is not None:
            _fiducia(p, -.02)
        return ("Il problema era una tabella sbagliata: trovata." if k != "no" else
                "Se la vedranno da soli.")


class Durata(Caso):
    area, ruolo, tema, giorno, scade = "finance", "chief_mechanic", "Endurance", 2, 3
    peso, cap = 1.3, False

    @staticmethod
    def nasce(gs, t, r):
        return {"ore": r.randint(14, 27)} if t.wec_nome and t.wec_livello > 0 else None

    @staticmethod
    def testo(gs, t, d):
        return ("La prova di durata si e' fermata",
                f"Trenta ore in programma, ferma alla {d['ore']}a: un disco del freno. Si puo' "
                f"ripetere tutto, o cambiare fornitore di pastiglie e fidarsi.")

    @staticmethod
    def scelte(gs, t, d):
        return [("rifai", "Si rifanno le trenta ore", "la macchina diventa piu' solida", .45),
                ("fida", "Si cambia pastiglia e via", "forse era solo quello", 0)]

    @staticmethod
    def consiglio(gs, t, d):
        return ("rifai", "a Le Mans quelle ore ci sono tutte") if t.cash > 15 else (
            "fida", "un'altra prova non ce la possiamo permettere")

    @staticmethod
    def fai(gs, t, d, k, r):
        su = .25 if k == "rifai" else r.choice((.10, -.20))
        t.wec_livello = round(max(1.0, t.wec_livello + su), 2)
        return ("Trenta ore senza toccarla." if k == "rifai" else
                "Era la pastiglia." if su > 0 else "Non era la pastiglia.")


class Prototipi(Caso):
    """Il fornitore chiama per provare le gomme dell'anno dopo: non e' il caso a
    portarlo, e' il suo calendario (core.gomme_nuove)."""
    ruolo, tema, giorno, scade, fisso = "technical_director", "gomme", 0, 2, True

    @staticmethod
    def nasce(gs, t, r):
        from . import gomme_nuove
        q = gomme_nuove.invito(gs, t)
        return None if q is None else {"quale": q, "anno": gs.season + 1}

    @staticmethod
    def testo(gs, t, d):
        cosa = "la costruzione" if d["quale"] < 2 else "le mescole"
        return (f"Prove delle gomme {d['anno']}",
                f"Il fornitore ci vuole in pista dopo la gara coi prototipi, per decidere "
                f"{cosa}. Chi gira adesso arriva all'inverno sapendo per che gomma sta "
                f"disegnando la macchina. I meccanici pero' tornano a casa due giorni dopo.")

    @staticmethod
    def scelte(gs, t, d):
        from .gomme_nuove import COSTO_GIORNO
        return [("due", "Due giorni", "si impara tutto, meccanici stanchi", 2 * COSTO_GIORNO),
                ("uno", "Un giorno solo", "si impara la meta'", COSTO_GIORNO),
                ("no", "Non questa volta", "la gomma nuova la vedremo d'inverno", 0)]

    @staticmethod
    def consiglio(gs, t, d):
        if t.pit_strength < 55:
            return "uno", "i meccanici sono gia' al limite"
        return "due", "e' l'unico modo di vedere quella gomma prima di dicembre"

    @staticmethod
    def fai(gs, t, d, k, r):
        from . import gomme_nuove
        giorni = {"due": 2, "uno": 1, "no": 0}[k]
        if not giorni:
            return "Il fornitore ha chiamato un'altra squadra."
        gomme_nuove.prova(gs, t, giorni)
        _soste(t, -0.7 * giorni)
        return (f"{'Due giorni' if giorni == 2 else 'Un giorno'} coi prototipi: sulla gomma "
                f"nuova siamo al {100 * min(1.0, gomme_nuove.preparazione(gs, t)):.0f}%.")


CASI = {"prototipi": Prototipi, "cena": Cena, "notte": Notte, "telefonata": Telefonata, "conti": Conti,
        "pilota_giu": PilotaGiu, "stampa": Stampa, "cassoni": Cassoni,
        "influenza": Influenza, "carbonio": Carbonio, "compagni": Compagni, "turni": Turni,
        "reclamo": Reclamo, "riserva": Riserva, "troupe": Troupe, "elettrica": Elettrica,
        "durata": Durata}


def _assetto(gs, team, r, verso: float) -> None:
    """Sposta la previsione dell'assetto verso il vero, o lontano se `verso` e' negativo."""
    from . import setup
    pista = gs.next_track
    if pista is None or not setup.has_paper(team, pista):
        return
    vero = team.car.optimal_setup(pista, cond=setup._attese(pista))
    for k, v in team.setup_paper.items():
        if verso > 0:
            v += (vero[k] - v) * verso
        else:
            v += r.uniform(.4, 1.0) * -verso * (1 if v >= vero[k] else -1)
        team.setup_paper[k] = _fra(v, 0.0, 100.0)


# ================================================================ la settimana
def ferma(gs) -> bool:
    """Quando un'agenda non c'e': d'inverno, e a campionato finito."""
    return gs.phase == "offseason" or gs.round >= len(gs.tracks)


def stato(gs, team) -> dict:
    """L'agenda di questa settimana: se non c'e' ancora, comincia il lunedi'."""
    s = team.settimana or {}
    if s.get("gara") != gs.round or s.get("stagione") != gs.season:
        vecchia = s
        s = {"gara": gs.round, "stagione": gs.season, "giorno": 0, "soste": 0.0,
             "piano": {}, "fatto": {}, "casi": [], "note": [],
             "attese": list(vecchia.get("attese") or []),
             "storia": list(vecchia.get("storia") or [])}
        team.settimana = s
        if not ferma(gs):
            _nasce(gs, team, s)
        else:
            s["giorno"] = PARTITI
    return s


def _caso(gs, tipo: str, d: dict) -> dict:
    return {"tipo": tipo, "dati": d, "giorno": CASI[tipo].giorno, "scade": CASI[tipo].scade,
            "scelta": "", "chi": "", "perche": "", "esito": "", "gara": gs.round,
            "stagione": gs.season}


def _nasce(gs, team, s) -> None:
    r = _dado("settimana", gs.seed, gs.season, gs.round, team.id)
    quanti = r.choices([q for q, _p in QUANTI], [p for _q, p in QUANTI])[0]
    recenti = {c["tipo"] for c in s["storia"][-8:]}
    voci = []
    for tipo, caso in CASI.items():
        if caso.fisso:
            d = caso.nasce(gs, team, r)
            if d is not None:
                s["casi"].append(_caso(gs, tipo, d))
                quanti += 1
            continue
        if tipo in recenti:
            continue
        d = caso.nasce(gs, team, r)
        if d is not None:
            voci.append((tipo, caso.peso, d))
    while voci and len(s["casi"]) < quanti:
        i = r.choices(range(len(voci)), [v[1] for v in voci])[0]
        tipo, _p, d = voci.pop(i)
        caso = CASI[tipo]
        # due cose dello stesso argomento nella stessa settimana si pestano
        if any(CASI[c["tipo"]].tema == caso.tema for c in s["casi"]):
            continue
        s["casi"].append(_caso(gs, tipo, d))
    s["casi"].sort(key=lambda c: (c["giorno"], c["scade"]))


def mia(gs, team, area: str) -> bool:
    """Se tocca a chi gioca, e non l'ha lasciato fare ad altri."""
    from . import ruoli
    if ruoli.solo_proprietario(gs) and gs.mandato:
        return False
    return bool(team.is_player and not team.settimana_auto and ruoli.decide(gs, area))


def aperti(gs, team) -> list:
    """I casi arrivati e ancora da decidere, il piu' urgente per primo."""
    s = stato(gs, team)
    voci = [c for c in s["casi"] if not c["scelta"] and c["giorno"] <= s["giorno"]]
    return sorted(voci, key=lambda c: c["scade"])


def racconta(gs, team, c: dict) -> tuple:
    return CASI[c["tipo"]].testo(gs, team, c["dati"])


def scelte(gs, team, c: dict) -> list:
    """[(chiave, nome, cosa ci si aspetta, costo, si puo', perche' no)]"""
    from . import economy
    caso = CASI[c["tipo"]]
    fuori = []
    for k, nome, nota, costo in caso.scelte(gs, team, c["dati"]):
        ok, why = economy.can_afford(team, costo, gs, caso.cap) if costo else (True, "")
        fuori.append((k, nome, nota, costo, ok, why))
    return fuori


def responsabile(team, c: dict):
    return team.role(CASI[c["tipo"]].ruolo) or team.role("team_principal")


def _scegli_da_solo(gs, team, c: dict) -> tuple:
    """La scelta di chi ne risponde: la sua idea, se e' bravo; se no, va a naso."""
    k, perche = CASI[c["tipo"]].consiglio(gs, team, c["dati"])
    voci = [v[0] for v in scelte(gs, team, c) if v[4]]
    r = _dado("delega", gs.seed, c["stagione"], c["gara"], team.id, c["tipo"])
    chi = responsabile(team, c)
    testa = chi.management if chi else 55.0
    if k not in voci or r.random() > .55 + .42 * testa / 100.0:
        altri = [v for v in voci if v != k] or voci
        return r.choice(altri), "non c'era tempo per pensarci di piu'"
    return k, perche


def decidi(gs, team, c: dict, k: str, chi: str = "tu", perche: str = "") -> tuple:
    if c["scelta"]:
        return False, "Questa e' gia' decisa."
    voce = next((v for v in scelte(gs, team, c) if v[0] == k), None)
    if voce is None or not voce[4]:
        return False, voce[5] if voce else "Non e' una delle strade possibili."
    caso = CASI[c["tipo"]]
    titolo = racconta(gs, team, c)[0]
    _spesa(team, titolo, voce[3], caso.cap)
    r = _dado("esito", gs.seed, c["stagione"], c["gara"], team.id, c["tipo"], k)
    c.update(titolo=titolo, scelta=k, nome=voce[1], chi=chi, perche=perche)
    c["esito"] = caso.fai(gs, team, c["dati"], k, r)
    s = team.settimana
    if c["dati"].get("attesa"):
        s["attese"].append(c)
    s["storia"] = (s["storia"] + [{q: c.get(q, "") for q in (
        "tipo", "titolo", "nome", "chi", "perche", "esito", "gara", "stagione")}])[-STORIA:]
    return True, c["esito"]


def _delega(gs, team, c: dict, prefisso: str = "") -> str:
    k, perche = _scegli_da_solo(gs, team, c)
    chi = responsabile(team, c)
    ok, m = decidi(gs, team, c, k, chi.name if chi else "il reparto", prefisso + perche)
    return f"{c['titolo']}: {c['nome'].lower()}. {m}" if ok else ""


# ----------------------------------------------------------- le mezze giornate
def consiglia_sessione(gs, team, quale: str) -> str:
    if quale == "galleria":
        return ("pacchetto" if team.dev_projects else
                "taratura" if team.correlation < .55 else "dati")
    if quale == "simulatore":
        pil = [gs.drivers[i] for i in team.reserves if i in gs.drivers]
        if gs.round % 4 == 3 and any(p.potential - p.overall > 6 for p in pil):
            return "riserva"
        return "titolari"
    if any(k.ready < 2 for k in (team.kits or [])):
        return "ricambi"
    cm = team.role("chief_mechanic")
    return "riposo" if cm is not None and cm.morale < 58 else "soste"


def scelta_sessione(gs, team, quale: str) -> tuple:
    """(cosa si fa, se l'ha scelto chi gioca)."""
    k = stato(gs, team)["piano"].get(quale)
    return (k, True) if k else (consiglia_sessione(gs, team, quale), False)


def puo_sessione(gs, team, quale: str, k: str) -> tuple:
    if k == "pacchetto" and not team.dev_projects:
        return False, "Non c'e' nessun pacchetto in lavorazione."
    if k == "riserva" and not [i for i in team.reserves if i in gs.drivers]:
        return False, "Non abbiamo una riserva."
    if k == "ricambi" and not any(x.ready < 2 for x in (team.kits or [])):
        return False, "In fabbrica non manca nessun esemplare."
    return True, ""


def assegna(gs, team, quale: str, k: str) -> tuple:
    s = stato(gs, team)
    if quale in s["fatto"]:
        return False, "Quella mezza giornata e' gia' passata."
    ok, why = puo_sessione(gs, team, quale, k)
    if ok:
        s["piano"][quale] = k
    return ok, why


def _svolgi(gs, team, quale: str) -> str:
    from . import officina, testing
    s = stato(gs, team)
    k = scelta_sessione(gs, team, quale)[0]
    if not puo_sessione(gs, team, quale, k)[0]:
        k = consiglia_sessione(gs, team, quale)
        if not puo_sessione(gs, team, quale, k)[0]:
            k = {"galleria": "dati", "simulatore": "titolari", "box": "soste"}[quale]
    r = _dado("sessione", gs.seed, gs.season, gs.round, team.id, quale)
    esito = ""
    if k == "pacchetto":
        p = _progetto(team)
        _fiducia(p, .012 if quale == "galleria" else .007)
        esito = f"{p.label}: fiducia al {p.confidence * 100:.0f}%"
    elif k == "dati":
        part = team.dati_priorita or min(
            ("front_wing", "rear_wing", "floor", "sidepods"),
            key=lambda x: officina.dati(team, x))
        officina.impara(team, part, .03)
        esito = f"{C.CAR_PARTS[part]['label']}: ne sappiamo di piu'"
    elif k == "taratura":
        team.correlation = round(min(1.0, team.correlation + .010 * (1.2 - team.correlation)), 4)
        esito = "galleria e pista un po' piu' d'accordo"
    elif k == "titolari":
        _assetto(gs, team, r, .12)
        esito = "si parte da un assetto migliore"
    elif k == "riserva":
        p = r.choice([gs.drivers[i] for i in team.reserves if i in gs.drivers])
        testing._cresci(gs, p, 1)
        _morale([p], 2)
        esito = f"{p.last} ha girato tutto il giorno"
    elif k == "soste":
        _soste(team, 1.2)
        esito = "quaranta soste, le ultime pulite"
    elif k == "riposo":
        _morale([x for x in team.staff if x.role in ("chief_mechanic", "race_engineer",
                                                    "performance_engineer")], 3)
        esito = "a casa nel pomeriggio"
    elif k == "ricambi":
        kit = next(x for x in team.kits if x.ready < 2)
        kit.round_ready -= 1
        esito = f"{kit.label}: il secondo esemplare arriva prima"
    s["fatto"][quale] = [k, esito]
    return esito


# ------------------------------------------------------------- il tempo passa
def avanti(gs, team) -> list:
    """Chiude la giornata: si fa quello che era in agenda, e scadono le decisioni."""
    s = stato(gs, team)
    if s["giorno"] >= PARTITI:
        return []
    msgs = []
    oggi = s["giorno"]
    for c in s["casi"]:
        if not c["scelta"] and (c["scade"] <= oggi or not mia(gs, team, CASI[c["tipo"]].area)
                                and c["giorno"] <= oggi):
            in_ritardo = mia(gs, team, CASI[c["tipo"]].area)
            m = _delega(gs, team, c, "nessuno aveva deciso, e " if in_ritardo else "")
            if m:
                msgs.append(m)
    for quale, voce in SESSIONI.items():
        if voce[0] == oggi and quale not in s["fatto"]:
            _svolgi(gs, team, quale)
    s["giorno"] = oggi + 1
    _arriva(gs, team, s)
    return msgs


def _arriva(gs, team, s) -> None:
    """Quello che oggi non e' di chi gioca lo decide subito chi ne risponde."""
    if s["giorno"] >= PARTITI:
        return
    for c in s["casi"]:
        if not c["scelta"] and c["giorno"] == s["giorno"] \
                and not mia(gs, team, CASI[c["tipo"]].area):
            m = _delega(gs, team, c)
            if m and team.is_player:
                gs.push(m, "settimana")


def chiudi(gs) -> list:
    """Si parte: tutto quello che era rimasto lo decide chi ne risponde."""
    msgs = []
    if ferma(gs):
        return msgs
    for team in gs.teams.values():
        while stato(gs, team)["giorno"] < PARTITI:
            m = avanti(gs, team)
            if team.is_player:
                msgs += m
    for m in msgs:
        gs.push(m, "settimana")
    return msgs


def dopo_gara(gs) -> list:
    """I conti che arrivano dopo: promesse fatte, e chi se le ricorda."""
    msgs = []
    for team in gs.teams.values():
        s = team.settimana or {}
        restano = []
        for c in s.get("attese") or []:
            c["dati"]["attesa"] -= 1
            if c["dati"]["attesa"] > 0:
                restano.append(c)
                continue
            r = _dado("poi", gs.seed, c["stagione"], c["gara"], team.id, c["tipo"])
            m = CASI[c["tipo"]].poi(gs, team, c["dati"], r)
            if team.is_player:
                msgs.append(m)
        if s:
            s["attese"] = restano
            s["soste"] = 0.0
    return msgs


def lunedi(gs) -> None:
    """L'agenda nuova di chi gioca, e l'avviso di quello che lo aspetta."""
    if ferma(gs):
        return
    team = gs.player
    s = stato(gs, team)
    _arriva(gs, team, s)
    for c in aperti(gs, team):
        gs.push(f"{racconta(gs, team, c)[0]}: si decide entro {GIORNI[c['scade']]}.",
                "settimana")


# ------------------------------------------------------------ l'agenda da vedere
def agenda(gs, team) -> dict:
    """{(giorno 0..6, fascia 0..2): (titolo, sotto, tono, rimando)}

    Il tono dice di chi e' la voce: "scelta", "caso", "fatto", "pista", "viaggio",
    "lavoro". Il rimando e' la chiave della sessione, del caso o della pagina.
    """
    from . import tavolo
    s = stato(gs, team)
    pista = gs.next_track
    v = {}
    v[0, 0] = ("Riunione tecnica", "i cinque punti", "lavoro", "pagina:riunioni")
    q = tavolo.corrente(team) or next(
        (x for x in tavolo.stato(team)["attese"] if not x["passate"]), None)
    if q:
        v[0, 1] = ("Tavolo tecnico", tavolo.meta(q)["titolo"], "caso" if not q["scelta"]
                   else "fatto", "pagina:tavolo")
    for quale, (g, _ruolo, titolo, voci) in SESSIONI.items():
        k = s["fatto"][quale][0] if quale in s["fatto"] else scelta_sessione(gs, team, quale)[0]
        nome = next((n for kk, n, _x in voci if kk == k), "")
        v[g, 1 if quale == "box" else 0] = (titolo, nome, "fatto" if quale in s["fatto"]
                                            else "scelta", f"sessione:{quale}")
    if team.dev_projects:
        p = min(team.dev_projects, key=lambda x: x.races_left)
        v[1, 1] = ("Officina", p.label, "lavoro", "pagina:officina")
    if pista is not None:
        v[3, 0] = (f"Volo per {pista.name}", "", "viaggio", "")
        v[3, 1] = ("Giro di pista a piedi", "piloti e ingegneri", "viaggio", "")
        if pista.sprint:
            pro = {(4, 0): "Libere", (4, 1): "Qualifica sprint", (5, 0): "Sprint",
                   (5, 1): "Qualifica", (6, 1): "Gran Premio"}
        else:
            pro = {(4, 0): "Libere 1", (4, 1): "Libere 2", (5, 0): "Libere 3",
                   (5, 1): "Qualifica", (6, 1): "Gran Premio"}
        for dove, nome in pro.items():
            v[dove] = (nome, "", "pista", "")
    for i, c in enumerate(s["casi"]):
        if c["giorno"] > s["giorno"]:
            continue
        g = c["giorno"]
        f = next((f for f in (2, 1, 0) if (g, f) not in v), None)
        if f is None:
            f = 2
        v[g, f] = (racconta(gs, team, c)[0] if not c["scelta"] else c["titolo"],
                   f"entro {GIORNI[c['scade']]}" if not c["scelta"] else c["nome"],
                   "caso" if not c["scelta"] else "fatto", f"caso:{i}")
    return v
