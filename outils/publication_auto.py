#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Blog WI SERVICES : publication automatique de l'article de la semaine.

    python3 outils/publication_auto.py              publie le prochain article de la file d'attente
    python3 outils/publication_auto.py --verifier   contrôle les articles en attente, sans rien publier

Les articles prêts sont déposés dans contenu/a-publier/. Ils partent dans l'ordre alphabétique
des noms de fichiers (01-..., 02-..., etc.), un par semaine. À la publication, le script :
  - donne à l'article la date du jour (heure de Paris) ;
  - le déplace dans contenu/articles/AAAA-MM-JJ-slug.json ;
  - retire son titre de contenu/a-paraitre.json (« Prochains articles ») ;
  - regénère le blog et vérifie les liens (outils/publier.py --verifier).

Si un article a déjà été publié ces 6 derniers jours, rien n'est fait : une seule
publication par semaine, pour ne pas consommer les crédits Netlify inutilement.
"""
import datetime
import glob
import json
import os
import re
import sys
import unicodedata

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import publier  # noqa: E402

FILE_ATTENTE = os.path.join(publier.RACINE, 'contenu', 'a-publier')
ECART_MINIMUM = 7  # jours entre deux publications


def normaliser(titre):
    t = unicodedata.normalize('NFKC', titre).replace('’', "'").lower()
    return re.sub(r'\s+', ' ', t).strip()


def lire(chemin):
    with open(chemin, encoding='utf-8') as f:
        return json.load(f)


def ecrire_json(chemin, donnees):
    with open(chemin, 'w', encoding='utf-8') as f:
        json.dump(donnees, f, ensure_ascii=False, indent=2)
        f.write('\n')


def en_attente():
    return sorted(glob.glob(os.path.join(FILE_ATTENTE, '*.json')))


def preparer(a, date):
    """L'article tel qu'il sera publié : date du jour en premier, sans date de mise à jour."""
    reste = {k: v for k, v in a.items() if k not in ('date', 'date_maj')}
    return {'date': date, **reste}


def controler_file(date, deja_publies):
    erreurs, alertes, slugs = [], [], []
    for chemin in en_attente():
        nom = os.path.basename(chemin)
        try:
            a = preparer(lire(chemin), date)
        except (OSError, ValueError) as exc:
            erreurs.append(f'{nom} : JSON illisible ({exc})')
            continue
        avant = len(erreurs)
        # Le contrôle de publier.py attend un fichier date-slug.json : on lui donne ce nom-là.
        publier.controler(a, f'{date}-{a.get("slug", "")}.json', erreurs, alertes)
        erreurs[avant:] = [f'a-publier/{nom} : {m.split(" : ", 1)[1]}' for m in erreurs[avant:]]
        slug = a.get('slug')
        if slug in deja_publies:
            erreurs.append(f'a-publier/{nom} : slug « {slug} » déjà utilisé par un article publié')
        if slug in slugs:
            erreurs.append(f'a-publier/{nom} : slug « {slug} » utilisé deux fois dans la file')
        slugs.append(slug)
    return erreurs, alertes


def main():
    date = publier.aujourdhui()
    iso = date.isoformat()
    articles, erreurs, _ = publier.charger_articles()
    if erreurs:
        print('Les articles publiés ont des erreurs, corrigez-les d\'abord :')
        for err in erreurs:
            print(' -', err)
        return 1
    deja_publies = {a['slug'] for a in articles}

    erreurs, alertes = controler_file(iso, deja_publies)
    for a in alertes:
        print('Attention :', a)
    file = en_attente()
    if erreurs:
        print('File d\'attente : à corriger :')
        for err in erreurs:
            print(' -', err)
        # Seul un problème sur le prochain article empêche la publication de la semaine.
        prochain = f'a-publier/{os.path.basename(file[0])} :' if file else None
        if '--verifier' in sys.argv or any(err.startswith(prochain) for err in erreurs):
            return 1
    if '--verifier' in sys.argv:
        print(f'File d\'attente : {len(file)} article(s) prêt(s).')
        for chemin in file:
            print(' -', os.path.basename(chemin), '·', lire(chemin)['titre'])
        return 0

    if not file:
        print('Aucun article en attente dans contenu/a-publier/ : rien à publier cette semaine.')
        return 0
    if articles:
        dernier = datetime.date.fromisoformat(articles[0]['date'])
        if (date - dernier).days < ECART_MINIMUM:
            print(f'Un article a déjà été publié le {articles[0]["date"]} : '
                  f'prochaine publication à partir du {(dernier + datetime.timedelta(ECART_MINIMUM)).isoformat()}.')
            return 0

    source = file[0]
    a = preparer(lire(source), iso)
    ecrire_json(os.path.join(publier.DOSSIER_ARTICLES, f'{iso}-{a["slug"]}.json'), a)
    os.remove(source)

    if os.path.exists(publier.FICHIER_A_PARAITRE):
        prochains = lire(publier.FICHIER_A_PARAITRE)
        restants = [p for p in prochains if normaliser(p.get('titre', '')) != normaliser(a['titre'])]
        if len(restants) != len(prochains):
            ecrire_json(publier.FICHIER_A_PARAITRE, restants)

    print(f'Publié : « {a["titre"]} » ({iso}). Encore {len(file) - 1} article(s) en attente.')
    sys.argv = [sys.argv[0], '--verifier']
    return publier.main()


if __name__ == '__main__':
    sys.exit(main())
