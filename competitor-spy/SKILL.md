---
name: competitor-spy
description: À utiliser quand l'utilisateur veut suivre ou analyser des concurrents ou créateurs, comparer vues et engagement, comprendre pourquoi une vidéo a percé ou obtenir un rapport de veille concurrentielle ("espionne ce compte", "pourquoi ça marche chez eux", "que publient mes concurrents").
---

# Espion concurrentiel

Repérer les publications qui dépassent la normale **de leur propre compte**, puis expliquer pourquoi sans copier.

## Entrées
- 1 à 10 comptes ou URL publiques (ou la liste de `contenu/profil.md`), plateformes, période (défaut : 30 jours).
- Facultatif : `01-recherche.md`, export CSV ou captures de l'utilisateur.

## Sorties
Dans `contenu/AAAA-MM-JJ-<slug>/` :
- `concurrents.csv` : `compte,plateforme,url,date,vues,likes,commentaires,partages,format,accroche,hashtags,description,releve_le`. `format` = `court`, `long`, `image`… (un court ne se compare pas à un long). Donnée non visible = **case vide**, jamais une estimation ni 0.
- `contenu/historique-concurrents.csv` : tous les relevés datés, alimenté par `--historique`.
- `02-concurrents.md` : couverture des données ; publications hors norme ; analyse de chacune (accroche, format, durée, structure, appel à l'action) ; 3 enseignements ; 3 angles originaux ; ce qu'il ne faut pas copier.

## Procédure
0. YouTube : `python "<dossier de ce skill>/flux_youtube.py" UC… --out concurrents.csv` relève les 15 dernières vidéos par le flux public officiel, sans clé. L'identifiant `UC…` se trouve dans le code de la page de la chaîne (`channel_id=`).
1. Relever les publications publiques accessibles, environ 10 par compte si possible, avec la date du relevé. Inclure aussi les publications ordinaires : sans elles, pas de référence.
2. Calculer les écarts : `python "<dossier de ce skill>/outliers.py" concurrents.csv --historique ../historique-concurrents.csv` (`python3` sous macOS/Linux, `py` si `python` manque sous Windows).
3. Étudier d'abord les publications à 3× la médiane ou plus. Regarder la vidéo, la transcription ou des captures ; avec le titre seul, n'analyser que le titre.
4. Séparer **observé** (ce qu'on voit) et **hypothèse** (pourquoi cela a marché).
5. Lire le « Suivi » : gain de vues par jour depuis le relevé précédent, nouvelles publications.
6. « Motifs à tester » : accroche ou hashtag présent sur au moins 3 publications hors norme de 2 comptes et 1,5× plus fréquent que dans les ordinaires. C'est une association, pas une cause : parler de stratégie « à tester ». Aucun motif affiché = le dire, ne pas en inventer.

## Critères de qualité
- Chaque chiffre a une URL et une date de relevé.
- Une publication de moins de 7 jours est signalée : ses vues montent encore.
- Moins de 5 publications de référence pour un compte et un format : écrire « échantillon insuffisant », sans tendance.
- Les angles proposés changent l'exemple, la structure ou le point de vue, pas seulement les mots.

## Outils
- Requis : accès web aux pages, ou données fournies. Python 3.8+ pour `outliers.py`.
- Facultatif : API officielle YouTube Data (clé de l'utilisateur), navigateur connecté, connecteur d'analytique.
- TikTok, Instagram, Facebook et X masquent souvent leurs données sans connexion. Dans ce cas, demander des captures ou un export et le noter dans la couverture.

## Limites
Pas d'aspiration en masse, de faux compte, de contournement de connexion ni de collecte sur des particuliers. Aucun contact avec un concurrent.

## Suite
`pain-signal-miner` pour relier ces données à des problèmes signalés publiquement.
