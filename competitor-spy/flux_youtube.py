#!/usr/bin/env python3
"""Relève les 15 dernières vidéos publiques de chaînes YouTube par leur flux officiel, sans clé.

    python flux_youtube.py UCxxxxxxxxxxxxxxxxxxxxxx [autre_id] --out concurrents.csv

Une seule requête par chaîne, vers youtube.com/feeds/videos.xml. Commentaires et partages restent vides.
"""
import argparse
import csv
import datetime as dt
import re
import sys
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET

N = {"a": "http://www.w3.org/2005/Atom", "m": "http://search.yahoo.com/mrss/"}
CHAMPS = "compte,plateforme,url,date,vues,likes,commentaires,partages,format,accroche,hashtags,description,releve_le".split(",")


def lignes(xml, aujourdhui):
    if b"<!DOCTYPE" in xml or b"<!ENTITY" in xml:
        raise ValueError("flux inattendu")
    f = ET.fromstring(xml)
    compte = f.findtext("a:author/a:name", "", N) or f.findtext("a:title", "", N)
    for e in f.findall("a:entry", N):
        url = e.find("a:link", N).get("href")
        d = e.findtext("m:group/m:description", "", N)
        s = e.find("m:group/m:community/m:statistics", N)
        r = e.find("m:group/m:community/m:starRating", N)
        titre = e.findtext("a:title", "", N)
        yield {"compte": compte, "plateforme": "youtube", "url": url, "date": e.findtext("a:published", "", N)[:10],
               "vues": s.get("views", "") if s is not None else "", "likes": r.get("count", "") if r is not None else "",
               "commentaires": "", "partages": "", "format": "court" if "/shorts/" in url else "long", "accroche": titre,
               "hashtags": " ".join(dict.fromkeys(re.findall(r"#\w+", titre + " " + d))),
               "description": re.sub(r"\s+", " ", d)[:500], "releve_le": aujourdhui}


def main(argv=None):
    for s in (sys.stdout, sys.stderr):
        s.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("ids", nargs="+")
    p.add_argument("--out", required=True)
    a = p.parse_args(argv)
    tout, echecs = [], 0
    for i in dict.fromkeys(a.ids[:10]):
        if not re.fullmatch(r"UC[\w-]{22}", i):
            print("identifiant refusé : %s (attendu : UC + 22 caractères)" % i, file=sys.stderr)
            echecs += 1
            continue
        try:
            with urllib.request.urlopen("https://www.youtube.com/feeds/videos.xml?channel_id=" + i, timeout=20) as r:
                L = list(lignes(r.read(5_000_000), dt.date.today().isoformat()))
            tout += L
            print("%s : %d vidéos" % (L[0]["compte"] if L else i, len(L)))
        except (urllib.error.URLError, TimeoutError, ET.ParseError, ValueError, AttributeError) as e:
            print("%s : flux indisponible (%s)" % (i, e), file=sys.stderr)
            echecs += 1
    if not tout:
        return 1
    with open(a.out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, CHAMPS)
        w.writeheader()
        w.writerows(tout)
    return 1 if echecs else 0


if __name__ == "__main__":
    sys.exit(main())
