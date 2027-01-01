# Apex Manager

Gioco manageriale di Formula 1, Formula E ed endurance in Python (pygame-ce,
Panda3D, numpy), tutto in italiano. Chi lo sviluppa lo gioca con l'eseguibile
Windows costruito dalle Actions: un errore che si vede solo su Windows e' un
errore vero. README.md descrive ogni funzione del gioco.

## Come si lavora
- Ramo di lavoro `claude/game-analysis-l4v034`: commit e push li', niente PR se
  non chieste. `main` va avanti solo col permesso di chi sviluppa. La build
  Windows parte anche dai rami `claude/...` dei thread del progetto.
- Commit in italiano, nella forma `Area: cosa cambia` (vedi `git log`).
- Dopo un push che tocca il gioco si controlla la corsa "Build Windows e allega
  alla release" (`.github/workflows/windows.yml`) e si da' il link
  all'artefatto `ApexManager-installatore`. Una release che resta si fa solo
  con un tag `v*`.
- In un contenitore cloud nuovo le librerie mancano:
  `python3 -m pip install -r requirements.txt` (il `pip` nudo puo' puntare a
  un altro Python).

## Comandi
- `python main.py`: avvio. `python main.py --prova-3d`: controllo di Panda3D
  (lo usa la CI). `APEX_NO_PANDA=1`: vista 3D con moderngl.
- `/collaudo`: stagioni intere senza interfaccia, confrontate con le soglie di
  `.claude/skills/collaudo/soglie.json`. Dopo ogni modifica a game/sim,
  game/core, game/model.
- `/prova-ui`: tutte le pagine senza schermo, con la guardia dei 32 bit. Dopo
  ogni modifica a game/ui.
- `python tools/sonda_salvataggi.py` (o il subagent `custode-salvataggi`):
  le partite salvate prima si aprono ancora, e il salvataggio non perde niente.
- `python tools/prova_dal_vivo.py`: le gare a passo di schermo (1/60, 0.2, 1/3).
  Il collaudo corre solo a passi di un secondo e certi difetti non li vede.
  Dopo ogni modifica alle gare; ci mette circa un minuto.
- `python tools/sovrapposizioni.py`: scritte che si pestano, pagina per pagina.
- Hook in `.claude/settings.json`: dopo ogni modifica a un .py controlla il
  file; prima di ogni `git commit` prova i salvataggi. Se nega il commit si
  legge il motivo e si corregge, non si aggira.
- `/revise-claude-md`: a fine sessione, per aggiornare questo file.

## Trappole
- Salvataggi: la carriera passa da un eseguibile all'altro. In `from_dict` un
  campo nuovo si legge con `.get(chiave, predefinito)`, mai con `td["..."]`.
  Un attributo che non finisce in `to_dict` torna in silenzio al valore di
  `data/` quando si ricarica. Anche il generatore (`gs.rng`) si salva: una
  partita ricaricata riparte dallo stesso punto.
- Taratura dei circuiti: `game/core/taratura.py` la tiene in cache con una
  chiave fatta dai sorgenti in `_MODULI`. Un modulo nuovo del modello del giro
  va aggiunto li', se no si rileggono tarature vecchie.
- Windows: pygame rifiuta un rettangolo con un numero oltre i 32 bit
  ("Argument must be rect style object"), Linux lo tronca senza dire niente.
  Scale HD e cursori con minimo uguale al massimo sono i casi visti.
- Eseguibile: `apex.spec` esclude `direct` e i pezzi di Panda3D che non
  servono, e tiene Cg (serve a libpandagl). Un import nuovo di Panda3D
  funziona dai sorgenti ma puo' mancare nell'exe.
- Generati dalla CI, da non toccare a mano: `dintorni/*.json.gz`
  (dintorni.yml, OpenStreetMap, ODbL) e `grafica/` (grafica.yml).
- Monoposto: le quote dei flap e dei fianchi stanno in due posti, la forma
  (`monoposto_viva.py`) e lo shader che ci stende la livrea (`vernice3d.py`, con
  le misure della tela di `livree.py`): si cambiano insieme. Quello che
  distingue una squadra dall'altra sta in `forme_squadre.py`; ruote, ali,
  abitacolo e fondo sono in comune, e si costruiscono una volta sola.
- Vista 3D: Panda3D disegna fuori schermo (`vista_panda.py`,
  `motore_panda.py`) e pygame incolla il fotogramma; `vista3d.py` con moderngl
  fa da riserva. Stessi shader GLSL, y in alto.
- Vista realistica (`vista_viva.py`, da Media in su): l'alfa della scena e' la
  distanza dall'occhio, quindi niente multicampione, e i trasparenti non la
  toccano. Uno shader rifiutato non da' eccezioni, disegna nero: si controlla
  con `get_error_flag`. llvmpipe perdona cose che NVIDIA e AMD no: dopo aver
  toccato `shader3d.py` si passa ogni shader a `glslangValidator`.
- Chiudendo una vista 3D serve `motore_panda.ripulisci()`: Panda3D tiene in
  cache gli stati, e con loro le tele (trecento MB a ogni cambio pista).
- Equilibrio: le misure delle stagioni pulite (ritiri, safety car,
  giro/riferimento, eta' dei titolari, esordienti, dominio) e le soglie stanno
  in `.claude/skills/collaudo/soglie.json`. Se un collaudo non passa si
  corregge il gioco, non la soglia.

- Bandiere: `game/sim/direzione.py` (Formula 1 e Formula E insieme),
  `bandiere_gara.py` (rossa e blu) ed `endurance.py`; il disegno e' uno solo,
  `game/ui/segnali.py`. `game/ui/bandiere.py` invece sono quelle dei paesi.
- Gli errori che la partita salta per non fermarsi finiscono in `diario.txt`,
  accanto ai salvataggi (`game/core/diario.py`): e' il file da farsi mandare.
- Il nome di una squadra segue il title sponsor (`game/core/titoli.py`): si cambia
  `nome_titolo` in `data/teams.json`, non solo `name`. In Formula E ed endurance
  `fe_nome` e `wec_nome` sono chiavi delle classifiche: a schermo va `titoli.nome`.
- Livree: cosa cambia d'inverno lo decide `game/core/livrea.py` (temi, seme, passo:
  solo numeri nel salvataggio), come si disegna `game/ui/livree_temi.py`. Cambiare i
  numeri estratti li' ridisegna le macchine delle carriere gia' cominciate.
- Pagine a riposo: una scena che non si muove da' `riposa()` vero e si ridisegna
  venti volte al secondo. Chi ci mette un'animazione deve dare falso.

## Convenzioni
- Nomi, commenti, messaggi e testi in italiano.
- Niente lettere accentate nelle stringhe del codice: `piu'`, `e'`, oppure
  escape come `·`. Il README puo' usare gli accenti.
- I commenti spiegano il perche', in prosa (il tono e' quello di
  `game/core/taratura.py`).
- Quando cambia qualcosa che il giocatore vede si aggiorna il README.
