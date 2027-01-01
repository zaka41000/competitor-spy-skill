#!/usr/bin/env python3
"""Publications au-dessus de la normale de leur propre compte et de leur format. Sans réseau ni dépendance.

    python outliers.py concurrents.csv [--seuil 3] [--json] [--historique historique.csv]

Référence = médiane du même compte, de la même plateforme ET du même format (court, long, image...).
Une case "vues" vide ou illisible est ignorée et comptée, jamais remplacée.
Une publication de moins de 7 jours ne compte pas dans la médiane : ses vues montent encore.
--historique ajoute ce relevé au fichier et le compare au relevé précédent de chaque publication.
"""
import argparse
import csv
import datetime as dt
import json
import os
import re
import statistics
import sys

MIN_POSTS = 5
JOURS_MIN = 7
FORMATS = {"short": "court", "shorts": "court", "reel": "court", "reels": "court", "courte": "court",
           "video": "long", "vidéo": "long", "longue": "long"}
MOTIFS = {
    "question": r"\?",
    "chiffre": r"\d",
    "tutoriel": r"\b(how to|comment|tutorial|tuto|guide)\b",
    "négatif": r"\b(stop|never|don'?t|mistakes?|worst|wrong|arr[êe]te[rz]?|jamais|erreurs?|pire)\b",
    "nouveauté": r"\b(new|just|nouveau|nouvelle|vient de)\b",
    "s'adresse au public": r"\b(you|your|tu|ton|ta|tes|vous|votre|vos)\b",
}


def parse_views(text):
    """'1,2 M' -> 1200000 ; '8 k vues' -> 8000 ; '1.2K views' -> 1200 ; '12 345' -> 12345 ; '' -> None."""
    t = re.sub(r"[\s\u00a0\u202f]", "", (text or "").lower())
    t = re.sub(r"(devues|vues?|views?)$", "", t)
    m = re.fullmatch(r"(\d+(?:[.,]\d+)?)(k|m|md|b)", t)
    if m:
        return round(float(m.group(1).replace(",", ".")) * {"k": 1e3, "m": 1e6, "md": 1e9, "b": 1e9}[m.group(2)])
    if re.fullmatch(r"\d+|\d{1,3}(?:[.,]\d{3})+", t):
        return int(re.sub(r"[.,]", "", t))
    return None


def jour(text):
    try:
        return dt.date.fromisoformat((text or "").strip()[:10])
    except ValueError:
        return None


def lire(path):
    with open(path, newline="", encoding="utf-8-sig") as fh:
        sample = fh.readline()
        fh.seek(0)
        r = csv.DictReader(fh, delimiter=";" if sample.count(";") > sample.count(",") else ",")
        if not {"compte", "vues"} <= set(r.fieldnames or []):
            raise ValueError("colonnes requises : compte, vues")
        return [{k: (v or "").strip() for k, v in row.items() if k and not isinstance(v, list)} for row in r]


def cle(r):
    u = r.get("url", "")
    return (r.get("compte", ""), r.get("plateforme", ""), u) if u else None


def dedoublonner(rows):
    """Garde le relevé le plus récent de chaque URL. Sans URL, on ne peut pas savoir : on garde."""
    gardes, sans = {}, []
    for r in rows:
        k = cle(r)
        if k is None:
            sans.append(r)
        elif k not in gardes or r.get("releve_le", "") >= gardes[k].get("releve_le", ""):
            gardes[k] = r
    return list(gardes.values()) + sans, len(rows) - len(gardes) - len(sans)


def traits(r):
    t = (r.get("accroche") or "").lower()
    s = {"accroche : " + n for n, p in MOTIFS.items() if re.search(p, t)}
    tags = r.get("hashtags") or r.get("description") or ""
    return s | {h.lower() for h in re.findall(r"#\w+", tags + " " + t)}


def analyse(rows, threshold):
    rows, doublons = dedoublonner(rows)
    groups, ignored, sans_format, sans_age = {}, 0, 0, 0
    for r in rows:
        v = parse_views(r.get("vues"))
        if v is None:
            ignored += 1
            continue
        f = (r.get("format") or "").lower()
        f = FORMATS.get(f, f)
        sans_format += not f
        a, b = jour(r.get("date")), jour(r.get("releve_le"))
        age = (b - a).days if a and b and b >= a else None
        sans_age += age is None
        groups.setdefault((r.get("compte") or "?", r.get("plateforme") or "?", f or "non précisé"), []).append((v, age, r))
    accounts, hits, ordinaires = [], [], []
    for (acc, plat, form), items in sorted(groups.items()):
        ref = [v for v, age, _ in items if age is None or age >= JOURS_MIN]
        med = statistics.median(ref) if ref else 0
        enough = len(ref) >= MIN_POSTS
        accounts.append({"compte": acc, "plateforme": plat, "format": form, "publications": len(items),
                         "reference": len(ref), "mediane": med, "suffisant": enough})
        if not enough or med <= 0:
            continue
        for v, age, r in items:
            recent = age is not None and age < JOURS_MIN
            if v / med >= threshold:
                hits.append({"compte": acc, "plateforme": plat, "format": form, "vues": v,
                             "multiple": round(v / med, 1), "age_jours": age, "recente": recent,
                             "vues_par_jour": round(v / max(age, 1)) if age is not None else None,
                             "url": r.get("url", ""), "accroche": r.get("accroche", ""), "_t": traits(r)})
            elif not recent:
                ordinaires.append(traits(r))
    hits.sort(key=lambda h: -h["multiple"])
    motifs = []
    for t in sorted(set().union(*(h["_t"] for h in hits))) if hits else []:
        avec = [h for h in hits if t in h["_t"]]
        ph = len(avec) / len(hits)
        po = sum(t in o for o in ordinaires) / len(ordinaires) if ordinaires else None
        comptes = len({h["compte"] for h in avec})
        motifs.append({"motif": t, "hors_norme": len(avec), "total_hors_norme": len(hits),
                       "part_ordinaires": None if po is None else round(po, 2), "comptes": comptes,
                       "a_tester": len(avec) >= 3 and comptes >= 2 and po is not None and ph >= 1.5 * po})
    motifs.sort(key=lambda m: (-m["a_tester"], -m["hors_norme"], m["motif"]))
    for h in hits:
        del h["_t"]
    return {"seuil": threshold, "ignorees": ignored, "doublons": doublons, "sans_format": sans_format,
            "sans_age": sans_age, "comptes": accounts, "hors_norme": hits, "motifs": motifs}


def suivre(rows, path):
    """Ajoute le relevé à l'historique (sans répéter une URL pour un même jour) et rend les évolutions."""
    rows = [r for r in dedoublonner(rows)[0] if cle(r) and jour(r.get("releve_le"))]
    if not rows:
        raise ValueError("--historique demande les colonnes url et releve_le (AAAA-MM-JJ) remplies")
    vieux = lire(path) if os.path.exists(path) else []
    connus = {(cle(r), r.get("releve_le", "")[:10]) for r in vieux}
    evol, nouvelles = [], 0
    for r in rows:
        avant = [o for o in vieux if cle(o) == cle(r) and o.get("releve_le", "")[:10] < r["releve_le"][:10]]
        if not avant:
            nouvelles += 1
            continue
        o = max(avant, key=lambda x: x["releve_le"])
        a, b, j = parse_views(o.get("vues")), parse_views(r.get("vues")), jour(o["releve_le"])
        if a is not None and b is not None and j:
            n = (jour(r["releve_le"]) - j).days
            evol.append({"compte": r["compte"], "url": r["url"], "accroche": r.get("accroche", ""),
                         "gain": b - a, "jours": n, "gain_par_jour": round((b - a) / n)})
    ajout = [r for r in rows if (cle(r), r["releve_le"][:10]) not in connus]
    tout = vieux + ajout
    champs = list(dict.fromkeys(k for r in tout for k in r))
    tmp = path + ".tmp"
    with open(tmp, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, champs, restval="")
        w.writeheader()
        w.writerows(tout)
    os.replace(tmp, path)
    evol.sort(key=lambda e: -e["gain_par_jour"])
    return {"ajoutees": len(ajout), "jamais_vues": nouvelles, "evolutions": evol}


def main(argv=None):
    for s in (sys.stdout, sys.stderr):
        s.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("csv")
    ap.add_argument("--seuil", type=float, default=3.0)
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--historique", metavar="CSV")
    a = ap.parse_args(argv)
    try:
        rows = lire(a.csv)
        res = analyse(rows, a.seuil)
        if a.historique:
            if os.path.abspath(a.historique) == os.path.abspath(a.csv):
                raise ValueError("l'historique doit être un autre fichier que le relevé")
            res["suivi"] = suivre(rows, a.historique)
    except (OSError, ValueError) as exc:
        print("outliers: %s" % exc, file=sys.stderr)
        return 2
    if a.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0
    for c in res["comptes"]:
        print("%s (%s, %s) : %d publications, médiane %d vues sur %d%s" % (
            c["compte"], c["plateforme"], c["format"], c["publications"], c["mediane"], c["reference"],
            "" if c["suffisant"] else "  ÉCHANTILLON INSUFFISANT"))
    print("\nHors norme (>= %gx la médiane du compte pour ce format) :" % a.seuil)
    for h in res["hors_norme"]:
        print("  %5.1fx  %d vues  %s  %s  %s%s" % (h["multiple"], h["vues"], h["compte"], h["accroche"], h["url"],
                                                  "  (moins de 7 jours)" if h["recente"] else ""))
    if not res["hors_norme"]:
        print("  aucune")
    bons = [m for m in res["motifs"] if m["a_tester"]]
    print("\nMotifs à tester (au moins 3 publications hors norme, 2 comptes, 1,5x plus fréquents) :")
    for m in bons:
        print("  %s : %d/%d hors norme, %d %% des ordinaires" % (
            m["motif"], m["hors_norme"], m["total_hors_norme"], 100 * m["part_ordinaires"]))
    if not bons:
        print("  aucun")
    if "suivi" in res:
        s = res["suivi"]
        print("\nSuivi : %d ligne(s) ajoutée(s), %d publication(s) sans relevé précédent." % (s["ajoutees"], s["jamais_vues"]))
        for e in s["evolutions"][:10]:
            print("  %+d vues en %d j (%+d/j)  %s  %s" % (e["gain"], e["jours"], e["gain_par_jour"], e["accroche"], e["url"]))
    print("\n%d ligne(s) sans vues exploitables, %d doublon(s) retiré(s), %d sans format, %d sans âge calculable." % (
        res["ignorees"], res["doublons"], res["sans_format"], res["sans_age"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
