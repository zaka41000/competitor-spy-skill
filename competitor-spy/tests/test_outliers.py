import os, sys, tempfile, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import outliers as O, flux_youtube as F

def P(vues, url, compte="a", format="court", date="2026-11-01", accroche="x", releve_le="2026-12-31", **k):
    return dict(compte=compte, plateforme="yt", url=url, date=date, vues=str(vues), format=format, accroche=accroche, releve_le=releve_le, **k)

class T(unittest.TestCase):
    def test_vues(s):
        for t, v in {"1,2 M": 1200000, "8 k": 8000, "12 345": 12345, "1.2K views": 1200, "3 M de vues": 3000000, "1.234": 1234, "1B": 10**9, "": None, "beaucoup": None, "0": 0}.items():
            s.assertEqual(O.parse_views(t), v, t)
    def test_formats_separes(s):
        r = O.analyse([P(10000, "c%d" % i) for i in range(6)] + [P(200000, "l%d" % i, format="long") for i in range(5)], 3)
        s.assertEqual(r["hors_norme"], []); s.assertEqual(len(r["comptes"]), 2)
    def test_doublons(s):
        r = O.analyse([P(500, "u1")] * 4 + [P(500, "u2")], 3)
        s.assertEqual(r["doublons"], 3); s.assertFalse(r["comptes"][0]["suffisant"])
    def test_recente(s):
        r = O.analyse([P(1000, "u%d" % i) for i in range(5)] + [P(10, "n", date="2026-12-30"), P(9000, "m", date="2026-12-30")], 3)
        s.assertEqual((r["comptes"][0]["mediane"], r["comptes"][0]["reference"]), (1000, 5)); s.assertTrue(r["hors_norme"][0]["recente"])
    def test_motif_demande_deux_comptes(s):
        def jeu(cs): return [P(1000, "%s%d" % (c, i), compte=c) for c in "ab" for i in range(6)] + [P(9000, "h%d" % i, compte=c, accroche="Pourquoi ?") for i, c in enumerate(cs)]
        f = lambda cs: [m["motif"] for m in O.analyse(jeu(cs), 3)["motifs"] if m["a_tester"]]
        s.assertEqual(f("aab"), ["accroche : question"]); s.assertEqual(f("aaa"), [])
    def test_historique(s):
        with tempfile.TemporaryDirectory() as d:
            h = os.path.join(d, "h.csv")
            s.assertEqual(O.suivre([P(100, "u", releve_le="2026-12-01")], h)["ajoutees"], 1)
            r = O.suivre([P(400, "u", releve_le="2026-12-11")], h)
            s.assertEqual((r["evolutions"][0]["gain"], r["evolutions"][0]["gain_par_jour"]), (300, 30))
            s.assertEqual(O.suivre([P(400, "u", releve_le="2026-12-11")], h)["ajoutees"], 0)
    def test_flux_piege(s):
        with s.assertRaises(ValueError): list(F.lignes(b'<!DOCTYPE x [<!ENTITY a "b">]><feed/>', "2027-01-01"))

if __name__ == "__main__": unittest.main()
