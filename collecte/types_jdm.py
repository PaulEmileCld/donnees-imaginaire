"""Types de liens JeuxDeMots, pour les 30 000 mots de la carte par l'usage.

La carte du site ne connaît que la force des associations libres (r_associated) : « chien » et « os » vont ensemble,
sans dire comment. JeuxDeMots dit aussi COMMENT deux mots vont ensemble : « animal » est un générique de « chien »,
« patte » en est une partie, « froid » est le contraire de « chaud », etc. Ce script récupère ces liens typés,
mot par mot, et garde ceux qui relient deux mots de la liste. Il sert au miroir du jeu « Au fil des mots » :
dire si une réponse va vers une catégorie, un exemple, une partie, un contraire, un lieu…

Une requête par mot (tous les types d'un coup), une toutes les 1,2 s, 5 h au plus par passage ; reprend là où il s'est
arrêté (cache.jsonl.gz). Données JeuxDeMots (LIRMM), licence CC0."""
PAUSE = 1.2; DUREE_MAX = 5 * 3600; PAR_TYPE = 60
import json, os, time, csv, gzip, glob, urllib.request, urllib.parse, urllib.error
API = "https://jdm-api.demo.lirmm.fr/v0"
UA = {"User-Agent": "donnees-imaginaire (https://github.com/PaulEmileCld/donnees-imaginaire)"}
R = "resultats_types"; os.makedirs(R, exist_ok=True); T0 = time.time()
# les types utiles au miroir (identifiants de reperage2/RELATION_LIST.txt, noms de reperage2/types.json)
TYPES = {3: "domaine", 5: "synonyme", 6: "générique", 7: "contraire", 8: "spécifique", 9: "partie", 10: "tout",
         13: "action>agent", 14: "action>patient", 15: "chose>lieu", 16: "action>instrument", 17: "caractéristique",
         23: "caractéristique-1", 24: "agent typique-1", 25: "instrument>action", 26: "patient-1", 28: "lieu>chose",
         41: "conséquence", 42: "cause", 53: "produit", 54: "est le produit de", 67: "similaire", 78: "co-hyponyme"}

# la même liste que la carte par l'usage (collecte/usage_jdm.py) : les mots usuels, plus ceux de Durand
infos = {r["mot"]: r for r in csv.DictReader(open("collecte/mots_usage.csv", encoding="utf-8"))}
acc = json.load(open("collecte/accents.json", encoding="utf-8"))
for m in open("collecte/mots_durand.txt", encoding="utf-8").read().split():
    f = acc.get(m) or m.lower()
    infos.setdefault(f, {"mot": f, "rang": ""})
LISTE = set(infos)
rang = lambda m: int(infos[m].get("rang") or 99999)

cache = {}
for fich in sorted(glob.glob(f"{R}/cache*.jsonl.gz")):
    for l in gzip.open(fich, "rt", encoding="utf-8"):
        if l.strip(): e = json.loads(l); cache[e["q"]] = e

def url(nom, ids, forme):
    q = urllib.parse.quote(nom)
    if forme == "repete": t = "&".join(f"types_ids={i}" for i in ids)
    else: t = "types_ids=" + ",".join(str(i) for i in ids)
    return f"{API}/relations/from/{q}?{t}&min_weight=1&limit=20000"
def get(u):
    time.sleep(PAUSE)
    try:
        with urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=180) as r: return json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e: return None if e.code == 404 else {"erreur": e.code}
    except Exception as e: return {"erreur": str(e)}

# la forme des paramètres : l'API attend une liste de types ; on vérifie sur « chien » laquelle elle comprend
etat0 = {}
if os.path.exists(f"{R}/etat.json"):
    try: etat0 = json.load(open(f"{R}/etat.json"))
    except Exception: etat0 = {}
FORME = etat0.get("forme")
if not FORME:
    for forme in ("repete", "virgule"):
        d = get(url("chien", [6, 9], forme))
        vus = {r["type"] for r in (d or {}).get("relations", [])} if d and "erreur" not in d else set()
        if vus == {6, 9}: FORME = forme; break   # les deux types demandés, et eux seuls
    if not FORME: FORME = "un_par_un"   # repli : un type par requête (plus lent)
IDS = list(TYPES)

def relations(nom):
    """Tous les liens typés qui partent de « nom » vers un autre mot de la liste : {type: [[cible, poids], ...]}."""
    paquets = [IDS] if FORME != "un_par_un" else [[i] for i in IDS]
    sortie = {}
    for ids in paquets:
        d = get(url(nom, ids, FORME if FORME != "un_par_un" else "repete"))
        if d and "erreur" in d:
            time.sleep(20); d = get(url(nom, ids, FORME if FORME != "un_par_un" else "repete"))
        if d and "erreur" in d: return d
        if not d: continue
        noms = {n["id"]: n["name"] for n in d.get("nodes", [])}
        for rel in d.get("relations", []):
            c = noms.get(rel.get("node2")); t = rel.get("type")
            if t not in TYPES or not c or c == nom or c not in LISTE or (rel.get("w") or 0) <= 0: continue
            sortie.setdefault(str(t), []).append([c, rel["w"]])
    for t in sortie: sortie[t] = sorted(sortie[t], key=lambda x: -x[1])[:PAR_TYPE]
    return sortie

termine = True; erreurs = {}; consecutives = 0; neufs = 0
fc = gzip.open(f"{R}/cache.jsonl.gz", "at", encoding="utf-8")
try:
    for nom in sorted(LISTE, key=rang):   # les mots les plus usuels d'abord : ce sont ceux qu'on joue le plus
        if nom in cache: continue
        if time.time() - T0 > DUREE_MAX: raise TimeoutError
        d = relations(nom)
        if isinstance(d, dict) and "erreur" in d:
            erreurs[nom] = str(d["erreur"]); consecutives += 1
            if consecutives >= 15: raise TimeoutError   # serveur indisponible : on reprendra au prochain passage
            time.sleep(30); continue
        consecutives = 0
        e = {"q": nom, "t": d}; cache[nom] = e; fc.write(json.dumps(e, ensure_ascii=False) + "\n"); neufs += 1
        if neufs % 200 == 0: fc.flush()
except TimeoutError:
    termine = False
fc.close()

# la table : Source, Target, Type, Weight (le type en clair) ; et un résumé par type
nb = {}; total = 0
with gzip.open(f"{R}/types.csv.gz", "wt", newline="", encoding="utf-8") as f:
    w = csv.writer(f); w.writerow(["Source", "Target", "Type", "Weight"])
    for m, e in cache.items():
        for t, L in e["t"].items():
            for c, p in L:
                w.writerow([m, c, TYPES[int(t)], p]); nb[TYPES[int(t)]] = nb.get(TYPES[int(t)], 0) + 1; total += 1
etat = {"termine": termine, "forme": FORME, "mots": len(LISTE), "interroges": len(cache), "liens_types": total,
        "par_type": dict(sorted(nb.items(), key=lambda x: -x[1])), "erreurs": len(erreurs), "exemples_erreurs": dict(list(erreurs.items())[:10])}
json.dump(etat, open(f"{R}/etat.json", "w"), indent=1, ensure_ascii=False); print(etat)
if termine and not erreurs: open(f"{R}/TERMINE", "w").write("ok")
