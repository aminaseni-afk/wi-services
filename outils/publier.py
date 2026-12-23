#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Site WI SERVICES : génère toutes les pages du site et le blog.

    python3 outils/publier.py              génère les pages, le blog et le plan du site
    python3 outils/publier.py --verifier   génère, puis contrôle les liens internes du site

Les pages (Accueil, Prestations, Sinistres...) sont assemblées à partir de outils/modeles/ :
entete.html (menu), le contenu de la page dans pages/, contact.html (formulaire de devis,
ajouté en bas de chaque page) et pied.html.

Chaque article est un fichier JSON nommé AAAA-MM-JJ-slug.json (voir README.md).
Les identifiants Google Ads sont dans outils/suivi.json : tant qu'ils sont vides, le site n'a
ni bandeau de cookies ni code Google.
Le script n'utilise que la bibliothèque standard de Python.
"""
import datetime
import glob
import html
import json
import os
import re
import sys

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(RACINE, 'site')
DOSSIER_ARTICLES = os.path.join(RACINE, 'contenu', 'articles')
FICHIER_A_PARAITRE = os.path.join(RACINE, 'contenu', 'a-paraitre.json')
MODELES = os.path.join(RACINE, 'outils', 'modeles')
FICHIER_SUIVI = os.path.join(RACINE, 'outils', 'suivi.json')
BASE = 'https://wiservices.fr'

CATEGORIES = ['Sinistres', 'Chantiers', 'Copropriétés', 'Entreprises', 'Conseils pratiques']
MOIS = ['janvier', 'février', 'mars', 'avril', 'mai', 'juin', 'juillet', 'août',
        'septembre', 'octobre', 'novembre', 'décembre']
ETOILE = 'M330 0Q333.5 30.5 364 34Q333.5 37.5 330 68Q326.5 37.5 296 34Q326.5 30.5 330 0Z'

# Pictogrammes au trait (viewBox 0 0 24 24), dessinés en grand et en transparence sur les visuels.
ICONES = {
    'goutte': '<path d="M12 3s6 6.5 6 11a6 6 0 0 1-12 0c0-4.5 6-11 6-11z"/>',
    'flamme': '<path d="M12 3c.6 3.2 4.5 5.3 4.5 10a4.5 4.5 0 0 1-9 0c0-2.4 1.2-3.9 2.4-5 .1 1.8.8 3 2.1 3.6-.6-3.1-.6-5.9 0-8.6z"/>',
    'casque': '<path d="M3 18h18M5 18a7 7 0 0 1 14 0M10 11V6.5h4V11"/>',
    'immeuble': '<path d="M5 21V3h9v18M14 8h5v13M3 21h18M8 7h3M8 11h3M8 15h3M16 12h1M16 16h1"/>',
    'bureau': '<path d="M3 8h18v12H3zM9 8V5h6v3M3 13h18M11 12v2h2v-2"/>',
    'vitre': '<path d="M5 3h14v18H5zM12 3v18M5 12h14"/>',
    'seau': '<path d="M5 8h14l-1.5 12h-11zM7 8a5 5 0 0 1 10 0M4 8h16"/>',
}
ICONE_PAR_CATEGORIE = {'Sinistres': 'goutte', 'Chantiers': 'casque', 'Copropriétés': 'immeuble',
                       'Entreprises': 'bureau', 'Conseils pratiques': 'vitre'}

# Règles de contenu vérifiées automatiquement (motif, explication).
INTERDITS = [
    (r'\balgeco\b', "écrire « bungalows de chantier » et non « Algeco » (marque déposée)"),
    (r'\bamiante\b', "WI SERVICES ne traite pas l'amiante"),
    (r'\bplomb\b', "WI SERVICES ne traite pas le plomb"),
    (r'recherches? de fuites?', "WI SERVICES ne fait pas de recherche de fuite"),
]

ENCART_PAR_DEFAUT = {
    'titre': 'Besoin d\'un professionnel ?',
    'texte': 'WI SERVICES intervient à Marseille, à Aix-en-Provence et dans tout le département des '
             'Bouches-du-Rhône. Devis détaillé et gratuit sous 24 h.',
}

# Pages du site : chemin, fichier de contenu (outils/modeles/pages/), titre, description, onglet du menu,
# priorité dans le plan du site (None : absente du plan et non indexée), formulaire de contact en bas,
# date de la page si elle est plus récente que DATE_PAGES_FIXES, prestation déjà choisie dans ce formulaire.
PAGES = [
    {'chemin': '/', 'fichier': 'accueil', 'onglet': '/', 'priorite': '1.0',
     'titre': 'Entreprise de nettoyage à Marseille | WI SERVICES',
     'description': 'Nettoyage professionnel à Marseille et dans les Bouches-du-Rhône : sinistres, fins de chantier, '
                    'bureaux, copropriétés. Devis gratuit sous 24 h.'},
    {'chemin': '/prestations/', 'fichier': 'prestations', 'onglet': '/prestations/', 'priorite': '0.9',
     'titre': 'Prestations de nettoyage à Marseille | WI SERVICES', 'nom': 'Prestations',
     'description': 'Sinistres, fins de chantier, bases vie, bureaux, copropriétés et vitrerie : les prestations de '
                    'nettoyage de WI SERVICES à Marseille et dans les Bouches-du-Rhône.'},
    {'chemin': '/sinistres/', 'fichier': 'sinistres', 'onglet': '/sinistres/', 'priorite': '0.9',
     'titre': 'Nettoyage après sinistre à Marseille | WI SERVICES', 'nom': 'Sinistres',
     'description': 'Dégât des eaux, incendie, vandalisme : pompage, séchage, nettoyage et traitement des odeurs à '
                    'Marseille. Photos et devis détaillé pour votre assurance.'},
    {'chemin': '/nettoyage-restaurant-marseille/', 'fichier': 'nettoyage-restaurant-marseille',
     'onglet': '/prestations/', 'priorite': '0.8', 'date': '2026-12-23', 'prestation': 'Restaurant',
     'titre': 'Nettoyage de restaurant à Marseille | WI SERVICES', 'nom': 'Restaurants',
     'description': 'Salle, sols, sanitaires, vitrines : le nettoyage de votre restaurant à Marseille et '
                    'Aix-en-Provence, en dehors du service. Devis gratuit sous 24 h.'},
    {'chemin': '/realisations/', 'fichier': 'realisations', 'onglet': '/realisations/', 'priorite': '0.7',
     'titre': 'Nos réalisations en photos et vidéos | WI SERVICES', 'nom': 'Réalisations',
     'description': 'Avant et après : fins de chantier, vitrerie, bases vie et entretien, photographiés par nos '
                    'équipes à Marseille et dans les Bouches-du-Rhône.'},
    {'chemin': '/entreprise/', 'fichier': 'entreprise', 'onglet': '/entreprise/', 'priorite': '0.6',
     'titre': 'L\'entreprise, notre méthode, vos avis | WI SERVICES', 'nom': 'L\'entreprise',
     'description': 'WI SERVICES, entreprise de nettoyage fondée à Marseille par François Seni et Wakil : notre '
                    'méthode d\'intervention et les avis de nos clients.'},
    {'chemin': '/contact/', 'fichier': 'contact', 'onglet': '/contact/', 'priorite': '0.8',
     'titre': 'Contact et devis gratuit | WI SERVICES', 'nom': 'Contact',
     'description': 'Demandez votre devis gratuit à WI SERVICES : 06 50 79 13 31, contact@wiservices.fr, '
                    '100 avenue de Saint-Antoine, 13015 Marseille.'},
    {'chemin': '/mentions-legales/', 'fichier': 'mentions-legales', 'priorite': '0.2',
     'titre': 'Mentions légales | WI SERVICES',
     'description': 'Mentions légales du site wiservices.fr, édité par WI SERVICES, entreprise de nettoyage à Marseille.'},
    {'chemin': '/politique-confidentialite/', 'fichier': 'politique-confidentialite', 'priorite': '0.2',
     'titre': 'Politique de confidentialité | WI SERVICES',
     'description': 'Comment WI SERVICES collecte, utilise et protège les données transmises via le site wiservices.fr.'},
    {'chemin': '/merci/', 'fichier': 'merci', 'priorite': None, 'contact': False,
     'titre': 'Demande envoyée | WI SERVICES',
     'description': 'Votre demande de devis a bien été envoyée à WI SERVICES.'},
    {'chemin': '/404.html', 'fichier': '404', 'priorite': None,
     'titre': 'Page introuvable | WI SERVICES',
     'description': 'Cette page n\'existe pas ou a été déplacée.'},
]
DATE_PAGES_FIXES = '2026-12-15'


def e(texte):
    return html.escape(str(texte), quote=True)


def aujourdhui():
    try:
        from zoneinfo import ZoneInfo
        return datetime.datetime.now(ZoneInfo('Europe/Paris')).date()
    except Exception:  # pas de base de fuseaux horaires : heure de Paris approximative
        return (datetime.datetime.utcnow() + datetime.timedelta(hours=1)).date()


def date_fr(iso):
    d = datetime.date.fromisoformat(iso)
    jour = '1er' if d.day == 1 else str(d.day)
    return f'{jour} {MOIS[d.month - 1]} {d.year}'


def lire_suivi():
    """Identifiants Google Ads (outils/suivi.json), ou None tant qu'ils sont vides."""
    try:
        with open(FICHIER_SUIVI, encoding='utf-8') as f:
            s = json.load(f)
    except (OSError, ValueError) as exc:
        raise ValueError(f'outils/suivi.json : fichier illisible ({exc})')
    compte, formulaire = s.get('google_ads', '').strip(), s.get('conversion_formulaire', '').strip()
    if not compte and not formulaire:
        return None
    if not re.fullmatch(r'AW-\d{6,}', compte) or not re.fullmatch(r'[\w-]{8,}', formulaire):
        raise ValueError('outils/suivi.json : « google_ads » attend AW- suivi de chiffres et '
                         '« conversion_formulaire » le libellé de la conversion. Remplir les deux, ou aucun.')
    return {'compte': compte, 'conversion': f'{compte}/{formulaire}'}


def modele(nom):
    """Un modèle, sans les passages entre <!-- avec-suivi --> (ou <!-- sans-suivi -->) qui ne servent pas."""
    with open(os.path.join(MODELES, nom), encoding='utf-8') as f:
        s = f.read()
    a_garder, a_retirer = ('avec', 'sans') if lire_suivi() else ('sans', 'avec')
    s = re.sub(rf'<!-- {a_retirer}-suivi -->\n?.*?<!-- /{a_retirer}-suivi -->\n?', '', s, flags=re.S)
    return re.sub(rf'<!-- /?{a_garder}-suivi -->\n?', '', s).strip()


# ------------------------------------------------------------------ lecture et contrôle des articles

def textes(a):
    """Tous les textes d'un article, pour les contrôles de contenu."""
    out = [a.get('titre', ''), a.get('titre_seo', ''), a.get('description', ''), a.get('resume', ''),
           a.get('chapo', ''), a.get('a_retenir', '')]
    v = a.get('visuel') or {}
    out += [v.get('surtitre', ''), v.get('titre', ''), v.get('sous_titre', '')]
    for s in a.get('sections') or []:
        out.append(s.get('titre', ''))
        out += s.get('paragraphes') or []
    enc = a.get('encart') or {}
    out += [enc.get('titre', ''), enc.get('texte', '')]
    return [t for t in out if t]


def nombre_de_mots(a):
    corps = [a.get('chapo', ''), a.get('a_retenir', '')]
    for s in a['sections']:
        corps.append(s['titre'])
        corps += s['paragraphes']
    return len(re.findall(r"[\wÀ-ÿ’'-]+", ' '.join(corps)))


def controler(a, fichier, erreurs, alertes):
    nom = os.path.basename(fichier)

    def err(msg):
        erreurs.append(f'{nom} : {msg}')

    def longueur(champ, mini, maxi, valeur=None):
        v = a.get(champ) if valeur is None else valeur
        if not isinstance(v, str) or not v.strip():
            err(f'champ « {champ} » manquant')
        elif not mini <= len(v) <= maxi:
            err(f'« {champ} » fait {len(v)} caractères (attendu : {mini} à {maxi})')

    for champ in ('date', 'slug', 'categorie', 'titre', 'titre_seo', 'description', 'resume', 'chapo', 'visuel', 'sections'):
        if champ not in a:
            err(f'champ « {champ} » manquant')
    if erreurs and any(n.startswith(nom) for n in erreurs):
        return
    try:
        d = datetime.date.fromisoformat(a['date'])
        if d > aujourdhui():
            err(f'date {a["date"]} dans le futur')
    except ValueError:
        err(f'date « {a["date"]} » invalide (format AAAA-MM-JJ)')
    if a.get('date_maj'):
        try:
            m = datetime.date.fromisoformat(a['date_maj'])
            if m > aujourdhui() or a['date_maj'] < a['date']:
                err(f'date_maj {a["date_maj"]} incohérente')
        except ValueError:
            err(f'date_maj « {a["date_maj"]} » invalide (format AAAA-MM-JJ)')
    if not re.fullmatch(r'[a-z0-9]+(?:-[a-z0-9]+)*', a['slug']) or len(a['slug']) > 80:
        err(f'slug « {a["slug"]} » invalide (minuscules, chiffres et tirets, 80 caractères au plus)')
    if nom != f'{a["date"]}-{a["slug"]}.json':
        err(f'le fichier doit s\'appeler {a["date"]}-{a["slug"]}.json')
    if a['categorie'] not in CATEGORIES:
        err(f'catégorie « {a["categorie"]} » inconnue (choix : {", ".join(CATEGORIES)})')
    longueur('titre', 20, 110)
    longueur('titre_seo', 20, 65)
    if not a['titre_seo'].endswith(' | WI SERVICES'):
        err('« titre_seo » doit finir par « | WI SERVICES »')
    elif len(a['titre_seo']) > 60:
        alertes.append(f'{nom} : « titre_seo » un peu long ({len(a["titre_seo"])} caractères, idéal 60 au plus)')
    longueur('description', 70, 160)
    longueur('resume', 60, 260)
    longueur('chapo', 80, 500)
    v = a['visuel']
    if not isinstance(v, dict):
        err('« visuel » doit contenir surtitre, titre et sous_titre')
    else:
        longueur('visuel.surtitre', 3, 40, v.get('surtitre', ''))
        longueur('visuel.titre', 3, 32, v.get('titre', ''))
        longueur('visuel.sous_titre', 3, 70, v.get('sous_titre', ''))
        if v.get('icone') and v['icone'] not in ICONES:
            err(f'icône « {v["icone"]} » inconnue (choix : {", ".join(ICONES)})')
    sections = a['sections']
    if not isinstance(sections, list) or not 3 <= len(sections) <= 8:
        err('il faut entre 3 et 8 sections')
    else:
        for i, s in enumerate(sections, 1):
            longueur(f'section {i} titre', 5, 90, s.get('titre', ''))
            paras = s.get('paragraphes')
            if not isinstance(paras, list) or not 1 <= len(paras) <= 4:
                err(f'section {i} : il faut 1 à 4 paragraphes')
                continue
            for p in paras:
                longueur(f'section {i} paragraphe', 40, 900, p)
    if a.get('a_retenir'):
        longueur('a_retenir', 20, 300)
    if a.get('encart'):
        longueur('encart.titre', 5, 80, a['encart'].get('titre', ''))
        longueur('encart.texte', 40, 700, a['encart'].get('texte', ''))
    if any(n.startswith(nom) for n in erreurs):
        return
    mots = nombre_de_mots(a)
    if mots < 350:
        err(f'article trop court ({mots} mots, 350 au minimum)')
    elif mots > 1600:
        alertes.append(f'{nom} : article long ({mots} mots)')
    for t in textes(a):
        if '<' in t or '>' in t or '{{' in t or '}}' in t:
            err(f'texte avec balise ou gabarit non rempli : « {t[:60]} »')
        for motif, pourquoi in INTERDITS:
            if re.search(motif, t, flags=re.I):
                err(f'{pourquoi} : « {t[:70]} »')
        for phrase in re.split(r'(?<=[.!?])\s+', t):
            if re.search(r'assur', phrase, re.I) and re.search(r'pris(es?)? en charge', phrase, re.I) \
                    and 'selon votre contrat' not in phrase.lower():
                err(f'prise en charge par l\'assurance : ajouter « selon votre contrat » : « {phrase[:80]} »')


def charger_articles():
    erreurs, alertes, articles = [], [], []
    for fichier in sorted(glob.glob(os.path.join(DOSSIER_ARTICLES, '*.json'))):
        try:
            with open(fichier, encoding='utf-8') as f:
                a = json.load(f)
        except (OSError, ValueError) as exc:
            erreurs.append(f'{os.path.basename(fichier)} : JSON illisible ({exc})')
            continue
        controler(a, fichier, erreurs, alertes)
        articles.append(a)
    slugs = [a.get('slug') for a in articles]
    for s in sorted({s for s in slugs if slugs.count(s) > 1}):
        erreurs.append(f'slug « {s} » utilisé deux fois')
    articles.sort(key=lambda a: (a.get('date', ''), a.get('slug', '')), reverse=True)
    return articles, erreurs, alertes


# ------------------------------------------------------------------ morceaux de page

def tete(titre, description, chemin, og_type='website', jsonld=None, extra='', indexer=True):
    url = BASE + chemin
    robots = '' if indexer else '<meta name="robots" content="noindex, follow">\n'
    ld = f'<script type="application/ld+json">{json.dumps(jsonld, ensure_ascii=False)}</script>\n' if jsonld else ''
    return f'''<!doctype html>
<html lang="fr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(titre)}</title>
<meta name="description" content="{e(description)}">
{robots}<link rel="canonical" href="{url}">
<meta property="og:type" content="{og_type}">
<meta property="og:site_name" content="WI SERVICES">
<meta property="og:locale" content="fr_FR">
<meta property="og:title" content="{e(titre)}">
<meta property="og:description" content="{e(description)}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{BASE}/assets/img/og-wi-services.jpg">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#112240">
{extra}<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="icon" href="/favicon-32.png" sizes="32x32" type="image/png">
<link rel="apple-touch-icon" href="/apple-touch-icon.png">
<link rel="preload" href="/assets/fonts/fira-sans-latin-800-normal.woff2" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="/assets/fonts/fira-sans-latin-400-normal.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="/assets/css/site.css">
{ld}</head>'''


def entete(onglet, contact=True):
    """Le menu, avec l'onglet de la page en cours mis en évidence."""
    s = modele('entete.html')
    if onglet:
        s = s.replace(f'<a href="{onglet}">', f'<a href="{onglet}" aria-current="page">')
    if not contact:  # pas de formulaire en bas de cette page : le bouton mène à la page Contact
        s = s.replace('href="#devis"', 'href="/contact/"')
    return s


def formulaire(prestation=None):
    """Le formulaire de devis, avec la prestation de la page déjà choisie dans la liste."""
    s = modele('contact.html')
    if prestation:
        option = f'<option>{e(prestation)}</option>'
        if option not in s:
            raise ValueError(f'« {prestation} » absent de la liste des prestations (outils/modeles/contact.html)')
        s = s.replace(option, option.replace('<option>', '<option selected>'))
    return s


def bandeau_cookies():
    """Le bandeau de consentement et le script de suivi, si Google Ads est configuré."""
    suivi = lire_suivi()
    if not suivi:
        return ''
    return (modele('bandeau-cookies.html')
            + f'\n<script src="/assets/js/suivi.js" data-compte="{e(suivi["compte"])}"'
              f' data-conversion="{e(suivi["conversion"])}" defer></script>\n')


def page(titre, description, chemin, contenu, onglet=None, contact=True, indexer=True,
         og_type='website', jsonld=None, extra='', script='', prestation=None):
    entete_page = entete(onglet, contact)
    if contact:
        contenu = contenu + '\n\n' + formulaire(prestation)
    return f'''{tete(titre, description, chemin, og_type, jsonld, extra, indexer)}
<body>
<a class="lien-evitement" href="#contenu">Aller au contenu</a>

<div style="width: 100%; font-family: 'Fira Sans', system-ui, sans-serif; color: #112240; background: #ffffff">

{entete_page}
<main id="contenu">

{contenu}

</main>
{modele('pied.html')}
</div>
{bandeau_cookies()}{script}
</body>
</html>
'''


def visuel(a, ratio='16 / 9', min_h='230px', marge='28px', rayon='10px', taille_titre='clamp(36px, 6vw, 56px)',
           taille_sous_titre='24px', taille_surtitre='13px', etiquette=True):
    v = a['visuel']
    icone = ICONES[v.get('icone') or ICONE_PAR_CATEGORIE[a['categorie']]]
    role = f'role="img" aria-label="{e(a["titre"])}"' if etiquette else 'aria-hidden="true"'
    return f'''<div {role} style="position: relative; overflow: hidden; width: 100%; aspect-ratio: {ratio}; min-height: {min_h}; border-radius: {rayon}; background: #112240; color: #ffffff; display: flex; flex-direction: column; justify-content: flex-end; gap: 8px; padding: {marge}; box-sizing: border-box">
<svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="#2F6AAE" stroke-width="0.6" style="position: absolute; right: -6%; top: -12%; width: 62%; height: auto; opacity: 0.55">{icone}</svg>
<svg aria-hidden="true" viewBox="296 0 68 68" style="position: relative; display: block; width: 30px; height: 30px; margin-bottom: auto"><path fill="#96C4EA" d="{ETOILE}"/></svg>
<div style="position: relative; font-size: {taille_surtitre}; font-weight: 600; letter-spacing: 0.14em; text-transform: uppercase; color: #96C4EA">{e(v["surtitre"])}</div>
<div style="position: relative; font-size: {taille_titre}; line-height: 1.05; font-weight: 800">{e(v["titre"])}</div>
<div style="position: relative; font-size: {taille_sous_titre}; line-height: 1.3; font-weight: 500; color: #D5E3F1">{e(v["sous_titre"])}</div>
</div>'''


def lecture(a):
    return max(2, round(nombre_de_mots(a) / 200))


def a_lire_aussi(a, articles):
    autres = [x for x in articles if x['slug'] != a['slug']]
    choix = [x for x in autres if x['categorie'] == a['categorie']][:2]
    choix += [x for x in autres if x not in choix][:3 - len(choix)]
    if not choix:
        return ''
    liens = '\n'.join(f'<a href="/blog/{x["slug"]}/" style="font-size: 16.5px">{e(x["titre"])}</a>' for x in choix)
    return f'''<div style="border-top: 1px solid #E3EAF2; padding-top: 24px; display: flex; flex-direction: column; gap: 12px">
<div style="font-size: 18px; font-weight: 700">À lire aussi</div>
{liens}
</div>'''


def page_article(a, articles):
    chemin = f'/blog/{a["slug"]}/'
    sections = '\n\n'.join(
        '<section style="display: flex; flex-direction: column; gap: 10px; padding-top: 6px">\n'
        f'<h2 style="margin: 0; font-size: 25px; line-height: 1.25; font-weight: 700">{e(s["titre"])}</h2>\n'
        + '\n'.join(f'<p style="margin: 0; font-size: 17.5px; line-height: 1.75; color: #33445C">{e(p)}</p>' for p in s['paragraphes'])
        + '\n</section>' for s in a['sections'])
    retenir = ''
    if a.get('a_retenir'):
        retenir = f'''<aside style="background: #F4F7FB; border-left: 4px solid #112240; border-radius: 6px; padding: 20px 24px; display: flex; flex-direction: column; gap: 6px">
<div style="font-size: 15px; font-weight: 700; letter-spacing: 0.04em; text-transform: uppercase; color: #2F6AAE">À retenir</div>
<p style="margin: 0; font-size: 17px; line-height: 1.6">{e(a["a_retenir"])}</p>
</aside>'''
    video = ''
    if a.get('video'):
        v = a['video']
        video = (f'<figure style="margin: 0; display: flex; flex-direction: column; align-items: center; gap: 10px">'
                 f'<video src="{e(v["src"])}" poster="{e(v["poster"])}" controls playsinline preload="none" aria-label="{e(v["titre"])}" '
                 f'style="display: block; width: 100%; max-width: 360px; aspect-ratio: 9 / 16; object-fit: cover; border-radius: 10px; background: #0B1830"></video>'
                 f'<figcaption style="font-size: 15px; color: #4A5B73">{e(v["titre"])}</figcaption></figure>')
    enc = a.get('encart') or ENCART_PAR_DEFAUT
    encart = f'''<section style="background: #112240; color: #ffffff; border-radius: 12px; padding: 32px; display: flex; flex-direction: column; gap: 14px">
<h2 style="margin: 0; font-size: 25px; line-height: 1.25; font-weight: 700">{e(enc["titre"])}</h2>
<p style="margin: 0; font-size: 17px; line-height: 1.7; color: #D5E3F1">{e(enc["texte"])}</p>
<div style="display: flex; flex-wrap: wrap; gap: 12px">
<a href="tel:+33650791331" style="background: #96C4EA; color: #112240; font-weight: 700; font-size: 16px; padding: 15px 22px; border-radius: 6px; text-decoration: none">Appeler le 06 50 79 13 31</a>
<a href="#devis" style="border: 1px solid #8FA6C2; color: #ffffff; font-weight: 600; font-size: 16px; padding: 14px 20px; border-radius: 6px; text-decoration: none">Demander un devis gratuit</a>
</div>
</section>'''
    corps = f'''<article style="max-width: 760px; margin: 0 auto; padding: 40px 20px 72px; display: flex; flex-direction: column; gap: 22px">
<nav aria-label="Fil d'Ariane" style="font-size: 14px; color: #6A7A90"><a href="/">Accueil</a> › <a href="/blog/">Blog</a> › <span>{e(a["categorie"])}</span></nav>
<div style="align-self: flex-start; font-size: 12.5px; font-weight: 600; letter-spacing: 0.08em; text-transform: uppercase; color: #2F6AAE">{e(a["categorie"])}</div>
<h1 style="margin: 0; font-size: clamp(30px, 5vw, 42px); line-height: 1.12; font-weight: 800">{e(a["titre"])}</h1>
<div style="font-size: 14.5px; color: #6A7A90">Publié le <time datetime="{a["date"]}">{date_fr(a["date"])}</time> · {lecture(a)} min de lecture · Par l'équipe WI SERVICES</div>
{visuel(a)}
<p style="margin: 0; font-size: 20px; line-height: 1.6; color: #33445C">{e(a["chapo"])}</p>
{video}
{sections}

{retenir}

{encart}

{a_lire_aussi(a, articles)}
</article>'''
    court = a['titre_seo'].rsplit(' | ', 1)[0]
    jsonld = {'@context': 'https://schema.org', '@graph': [
        {'@type': 'BlogPosting', 'headline': a['titre'], 'description': a['description'],
         'datePublished': a['date'], 'dateModified': a.get('date_maj', a['date']), 'inLanguage': 'fr-FR',
         'articleSection': a['categorie'], 'wordCount': nombre_de_mots(a),
         'mainEntityOfPage': BASE + chemin, 'image': f'{BASE}/assets/img/og-wi-services.jpg',
         'author': {'@type': 'Organization', 'name': 'WI SERVICES', 'url': f'{BASE}/'},
         'publisher': {'@type': 'Organization', 'name': 'WI SERVICES',
                       'logo': {'@type': 'ImageObject', 'url': f'{BASE}/assets/img/logo-wi-services.png'}}},
        {'@type': 'BreadcrumbList', 'itemListElement': [
            {'@type': 'ListItem', 'position': 1, 'name': 'Accueil', 'item': f'{BASE}/'},
            {'@type': 'ListItem', 'position': 2, 'name': 'Blog', 'item': f'{BASE}/blog/'},
            {'@type': 'ListItem', 'position': 3, 'name': court, 'item': BASE + chemin}]}]}
    extra = f'<meta property="article:published_time" content="{a["date"]}">\n'
    return page(a['titre_seo'], a['description'], chemin, corps, onglet='/blog/',
                og_type='article', jsonld=jsonld, extra=extra)


def carte_une(a):
    return f'''<article data-categorie="{e(a["categorie"])}" style="display: flex; flex-wrap: wrap; gap: 40px; align-items: center; border: 1px solid #E3EAF2; border-radius: 12px; padding: 28px; background: #F4F7FB">
<div style="flex: 1 1 420px; min-width: 0">
{visuel(a, ratio="16 / 10", taille_titre="clamp(30px, 4.8vw, 44px)", taille_sous_titre="18px")}
</div>
<div style="flex: 1 1 460px; min-width: 0; display: flex; flex-direction: column; gap: 14px">
<div style="display: flex; flex-wrap: wrap; gap: 10px; align-items: center; font-size: 13.5px; color: #4A5B73"><span style="background: #112240; color: #ffffff; font-weight: 600; padding: 4px 10px; border-radius: 4px">Dernier article</span><span>{e(a["categorie"])} · <time datetime="{a["date"]}">{date_fr(a["date"])}</time> · {lecture(a)} min de lecture</span></div>
<h2 style="margin: 0; font-size: clamp(25px, 3.6vw, 32px); line-height: 1.18; font-weight: 800"><a href="/blog/{a["slug"]}/" style="color: #112240; text-decoration: none">{e(a["titre"])}</a></h2>
<p style="margin: 0; font-size: 17px; line-height: 1.65; color: #4A5B73">{e(a["resume"])}</p>
<a href="/blog/{a["slug"]}/" aria-label="Lire l'article : {e(a["titre"])}" style="align-self: flex-start; font-size: 16px; font-weight: 700">Lire l'article</a>
</div>
</article>'''


def carte(a):
    petit = visuel(a, min_h='150px', marge='20px', rayon='0', taille_titre='clamp(24px, 3vw, 30px)',
                   taille_sous_titre='15px', taille_surtitre='12px', etiquette=False)
    return f'''<article data-categorie="{e(a["categorie"])}" style="border: 1px solid #E3EAF2; border-radius: 10px; overflow: hidden; display: flex; flex-direction: column">
<a href="/blog/{a["slug"]}/" tabindex="-1" aria-hidden="true" style="display: block; text-decoration: none">{petit}</a>
<div style="padding: 22px 24px 24px; display: flex; flex-direction: column; gap: 10px; flex: 1">
<div style="font-size: 12.5px; font-weight: 600; letter-spacing: 0.08em; text-transform: uppercase; color: #2F6AAE">{e(a["categorie"])}</div>
<h3 style="margin: 0; font-size: 19px; line-height: 1.35; font-weight: 700"><a href="/blog/{a["slug"]}/" style="color: #112240; text-decoration: none">{e(a["titre"])}</a></h3>
<p style="margin: 0; font-size: 15.5px; line-height: 1.6; color: #4A5B73">{e(a["resume"])}</p>
<div style="margin-top: auto; font-size: 14px; color: #6A7A90"><time datetime="{a["date"]}">{date_fr(a["date"])}</time> · {lecture(a)} min de lecture</div>
</div>
</article>'''


def sujets_a_paraitre(articles):
    try:
        with open(FICHIER_A_PARAITRE, encoding='utf-8') as f:
            sujets = json.load(f)
    except (OSError, ValueError):
        return []
    publies = {a['titre'].strip().lower() for a in articles}
    return [s for s in sujets if s.get('titre') and s.get('categorie') and s['titre'].strip().lower() not in publies][:6]


def page_blog(articles):
    blocs = []
    filtres, script, extra = '', '', ''
    if len(articles) >= 4:
        cats = [c for c in CATEGORIES if any(a['categorie'] == c for a in articles)]
        boutons = '\n'.join([f'<button type="button" class="filtre" data-filtre="" aria-pressed="true">Tous les articles</button>']
                            + [f'<button type="button" class="filtre" data-filtre="{e(c)}" aria-pressed="false">{e(c)}</button>' for c in cats])
        filtres = f'<div role="group" aria-label="Filtrer les articles par catégorie" style="display: flex; flex-wrap: wrap; gap: 10px">\n{boutons}\n</div>'
        extra = ('<style>.filtre{border:1px solid #C9D6E6;color:#112240;background:#fff;font-size:14.5px;font-weight:600;'
                 'padding:9px 16px;border-radius:6px;cursor:pointer}.filtre[aria-pressed="true"]{border-color:#112240;'
                 'color:#fff;background:#112240}[data-categorie][hidden]{display:none!important}</style>\n')
        script = ('<script>document.querySelectorAll("[data-filtre]").forEach(function(b){b.addEventListener("click",function(){'
                  'var f=b.getAttribute("data-filtre");document.querySelectorAll("[data-filtre]").forEach(function(x){'
                  'x.setAttribute("aria-pressed",x===b?"true":"false")});document.querySelectorAll("[data-categorie]").forEach('
                  'function(c){c.hidden=!!f&&c.getAttribute("data-categorie")!==f})})});</script>')
        blocs.append(filtres)
    if articles:
        blocs.append(carte_une(articles[0]))
    if len(articles) > 1:
        cartes = '\n\n'.join(carte(a) for a in articles[1:])
        blocs.append(f'''<div style="display: flex; flex-direction: column; gap: 20px">
<h2 style="margin: 0; font-size: 26px; font-weight: 800">Tous les articles</h2>
<div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 300px), 1fr)); gap: 20px">

{cartes}

</div>
</div>''')
    sujets = sujets_a_paraitre(articles)
    if sujets:
        cartes = '\n\n'.join(f'''<article style="border: 1px solid #E3EAF2; border-radius: 10px; padding: 24px; display: flex; flex-direction: column; gap: 10px">
<div style="font-size: 12.5px; font-weight: 600; letter-spacing: 0.08em; text-transform: uppercase; color: #2F6AAE">{e(s["categorie"])}</div>
<h3 style="margin: 0; font-size: 19px; line-height: 1.35; font-weight: 700">{e(s["titre"])}</h3>
<div style="margin-top: auto; font-size: 14px; color: #6A7A90">À paraître</div>
</article>''' for s in sujets)
        blocs.append(f'''<div style="display: flex; flex-direction: column; gap: 20px">
<h2 style="margin: 0; font-size: 26px; font-weight: 800">Prochains articles</h2>
<div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 320px), 1fr)); gap: 20px">

{cartes}

</div>
</div>''')
    liste = '\n\n'.join(blocs)
    corps = f'''{modele("blog-intro.html")}

<section style="background: #ffffff">
<div style="max-width: 1200px; margin: 0 auto; padding: 48px 20px clamp(56px, 8vw, 88px); display: flex; flex-direction: column; gap: 40px">
{liste}
</div>
</section>'''
    jsonld = {'@context': 'https://schema.org', '@graph': [
        {'@type': 'Blog', '@id': f'{BASE}/blog/#blog', 'name': 'Le blog WI SERVICES', 'url': f'{BASE}/blog/',
         'inLanguage': 'fr-FR',
         'publisher': {'@type': 'Organization', 'name': 'WI SERVICES',
                       'logo': {'@type': 'ImageObject', 'url': f'{BASE}/assets/img/logo-wi-services.png'}},
         'blogPost': [{'@type': 'BlogPosting', 'headline': a['titre'], 'url': f'{BASE}/blog/{a["slug"]}/',
                       'datePublished': a['date']} for a in articles]},
        {'@type': 'BreadcrumbList', 'itemListElement': [
            {'@type': 'ListItem', 'position': 1, 'name': 'Accueil', 'item': f'{BASE}/'},
            {'@type': 'ListItem', 'position': 2, 'name': 'Blog', 'item': f'{BASE}/blog/'}]}]}
    return page('Blog nettoyage professionnel à Marseille | WI SERVICES',
                'Conseils de professionnels du nettoyage : sinistres, fins de chantier, copropriétés et entretien des locaux à Marseille.',
                '/blog/', corps, onglet='/blog/', jsonld=jsonld, extra=extra, script=script)


def pages_du_site(articles):
    """Les pages fixes du site : {fichier de sortie : html}."""
    with open(os.path.join(MODELES, 'pages', 'donnees-structurees.json'), encoding='utf-8') as f:
        ld = json.load(f)
    sorties = {}
    for p in PAGES:
        contenu = modele(os.path.join('pages', p['fichier'] + '.html'))
        graphe = []
        if p['chemin'] == '/':
            graphe = ld['accueil']
        elif p.get('nom'):
            graphe = [{'@type': 'BreadcrumbList', 'itemListElement': [
                {'@type': 'ListItem', 'position': 1, 'name': 'Accueil', 'item': f'{BASE}/'},
                {'@type': 'ListItem', 'position': 2, 'name': p['nom'], 'item': BASE + p['chemin']}]}]
        if p['chemin'] == '/prestations/':
            graphe.append(ld['faq'])
        jsonld = {'@context': 'https://schema.org', '@graph': graphe} if graphe else None
        html_page = page(p['titre'], p['description'], p['chemin'], contenu, onglet=p.get('onglet'),
                         contact=p.get('contact', True), indexer=p['priorite'] is not None, jsonld=jsonld,
                         prestation=p.get('prestation'))
        sortie = p['chemin'].strip('/') or ''
        sortie = os.path.join(SITE, sortie) if sortie.endswith('.html') else os.path.join(SITE, sortie, 'index.html')
        sorties[sortie] = html_page
    return sorties


def plan_du_site(articles):
    derniere = articles[0]['date'] if articles else DATE_PAGES_FIXES
    lignes = []
    fixes = [(p['chemin'], p['priorite'], p.get('date', DATE_PAGES_FIXES)) for p in PAGES if p['priorite']]
    fixes.insert(1, ('/blog/', '0.8', DATE_PAGES_FIXES))
    for chemin, prio, maj in fixes:
        date = max(derniere, maj) if chemin in ('/', '/blog/') else maj
        lignes.append(f'  <url><loc>{BASE}{chemin}</loc><lastmod>{date}</lastmod><priority>{prio}</priority></url>')
    for a in articles:
        lignes.append(f'  <url><loc>{BASE}/blog/{a["slug"]}/</loc><lastmod>{a.get("date_maj", a["date"])}</lastmod><priority>0.7</priority></url>')
    return ('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
            + '\n'.join(lignes) + '\n</urlset>\n')


def ecrire(chemin, contenu):
    os.makedirs(os.path.dirname(chemin), exist_ok=True)
    with open(chemin, 'w', encoding='utf-8') as f:
        f.write(contenu)


# ------------------------------------------------------------------ contrôle des liens

def verifier_liens():
    erreurs = []
    for fichier in glob.glob(os.path.join(SITE, '**', '*.html'), recursive=True):
        with open(fichier, encoding='utf-8') as f:
            s = f.read()
        rel = os.path.relpath(fichier, SITE)
        if s.count('<h1') != 1 and not rel.startswith('qr'):
            erreurs.append(f'{rel} : {s.count("<h1")} titres h1')
        for lien in re.findall(r'(?:href|src|poster)="(/[^"]*)"', s):
            if lien.startswith('//'):
                continue
            chemin = lien.split('#')[0].split('?')[0]
            if not chemin:
                continue
            cible = os.path.join(SITE, chemin.lstrip('/'))
            if chemin.endswith('/'):
                cible = os.path.join(cible, 'index.html')
            if not os.path.exists(cible) and not os.path.exists(cible + '.html'):
                erreurs.append(f'{rel} : lien cassé {lien}')
    return erreurs


def main():
    articles, erreurs, alertes = charger_articles()
    try:
        lire_suivi()
    except ValueError as exc:
        erreurs.append(str(exc))
    for a in alertes:
        print('Attention :', a)
    if erreurs:
        print('Rien n\'a été généré. Corrigez d\'abord :')
        for err in erreurs:
            print(' -', err)
        return 1
    for a in articles:
        ecrire(os.path.join(SITE, 'blog', a['slug'], 'index.html'), page_article(a, articles))
    ecrire(os.path.join(SITE, 'blog', 'index.html'), page_blog(articles))
    ecrire(os.path.join(SITE, 'sitemap.xml'), plan_du_site(articles))
    pages = pages_du_site(articles)
    for chemin, contenu in pages.items():
        ecrire(chemin, contenu)
    connus = {a['slug'] for a in articles}
    for dossier in sorted(glob.glob(os.path.join(SITE, 'blog', '*', ''))):
        nom = os.path.basename(os.path.dirname(dossier))
        if nom not in connus:
            print(f'Attention : site/blog/{nom}/ ne correspond à aucun article (à supprimer à la main si besoin)')
    print(f'{len(articles)} article(s) généré(s), page Blog et plan du site à jour.')
    print(f'{len(pages)} page(s) du site générée(s) : accueil, prestations, sinistres, réalisations, entreprise, contact...')
    if '--verifier' in sys.argv:
        problemes = verifier_liens()
        if problemes:
            print('Problèmes trouvés :')
            for p in problemes:
                print(' -', p)
            return 1
        print('Contrôle des liens : aucun problème.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
