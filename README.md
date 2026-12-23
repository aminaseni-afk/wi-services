# Site WI SERVICES – wiservices.fr

Site de WI SERVICES, entreprise de nettoyage professionnel à Marseille. Il est hébergé sur Netlify : chaque envoi (push) sur la branche `main` met le site en ligne automatiquement.

**Attention aux crédits Netlify (offre gratuite).** Chaque mise en ligne consomme 15 crédits sur les 300 du mois. Si les crédits sont épuisés, Netlify met le site en pause jusqu'au mois suivant. Il faut donc regrouper les changements : une mise en ligne par semaine au plus.

## Organisation

| Dossier ou fichier | Rôle |
| --- | --- |
| `site/` | Les fichiers publiés : pages, images, vidéo, polices. |
| `contenu/articles/` | Les articles du blog, un fichier JSON par article. |
| `contenu/a-publier/` | Les articles prêts, publiés automatiquement un par semaine. |
| `contenu/a-paraitre.json` | Les sujets annoncés dans « Prochains articles » sur la page Blog. |
| `outils/publier.py` | Génère toutes les pages du site (Accueil, Prestations, Sinistres, Restaurants, Réalisations, L'entreprise, Contact, pages légales), le blog et le plan du site (`site/sitemap.xml`). |
| `outils/publication_auto.py` | Publie le prochain article de `contenu/a-publier/`. |
| `.github/workflows/article-de-la-semaine.yml` | Lance `publication_auto.py` chaque mardi matin. |
| `outils/modeles/` | Le menu (`entete.html`), le formulaire de devis ajouté en bas de chaque page (`contact.html`) et le pied de page (`pied.html`). |
| `outils/modeles/pages/` | Le contenu de chaque page du site, un fichier par page. |
| `outils/suivi.json` | Les identifiants Google Ads. Vides : ni bandeau de cookies ni code Google sur le site. |
| `outils/modeles/bandeau-cookies.html` | Le texte du bandeau de cookies. |
| `site/assets/js/suivi.js` | Le bandeau de cookies et le comptage des demandes de devis. |
| `netlify.toml` | Indique à Netlify de publier le dossier `site/`. |

Ne modifiez pas à la main les pages HTML de `site/` (sauf `site/qr/`) ni `site/sitemap.xml` : elles sont recréées par le script.

## Modifier une page du site

1. Modifier le texte dans `outils/modeles/pages/` (par exemple `prestations.html`). Pour le menu, c'est `outils/modeles/entete.html`, pour le formulaire de devis `outils/modeles/contact.html` : la modification s'applique alors à toutes les pages.
2. Lancer `python3 outils/publier.py --verifier`.
3. Envoyer sur `main` (une mise en ligne Netlify).

## Compter les demandes de devis venues de Google Ads

Le suivi est prêt mais éteint. Pour l'allumer :

1. Dans Google Ads, créer la conversion « Formulaire de devis » et noter son identifiant (`AW-` suivi de chiffres) et son libellé.
2. Les copier dans `outils/suivi.json` :

   ```json
   {
     "google_ads": "AW-…",
     "conversion_formulaire": "…"
   }
   ```

3. Lancer `python3 outils/publier.py --verifier`, puis envoyer sur `main`.

Le site affiche alors un bandeau « Tout refuser / Tout accepter » et un lien « Gérer les cookies » en bas de page, et la politique de confidentialité est complétée. Rien n'est chargé depuis Google sans l'accord du visiteur. Avec son accord, une demande est comptée quand le formulaire vient d'être envoyé et que la page `/merci/` s'affiche.

Dans les modèles, le texte placé entre `<!-- avec-suivi -->` et `<!-- /avec-suivi -->` n'apparaît que si le suivi est allumé, et celui entre `<!-- sans-suivi -->` et `<!-- /sans-suivi -->` que s'il est éteint.

## Publier un article

1. Créer `contenu/articles/AAAA-MM-JJ-titre-court.json` en partant d'un article existant.
2. Lancer `python3 outils/publier.py --verifier`. Le script refuse de générer si une règle n'est pas respectée et dit quoi corriger.
3. Envoyer sur `main` : `git add -A && git commit -m "Blog : ..." && git push`.

## Publication automatique chaque semaine

Chaque mardi vers 7 h 15 (heure de Paris), GitHub publie seul l'article suivant de la file d'attente et l'envoie sur `main` : Netlify met le site en ligne une fois, comme pour une publication à la main.

1. Déposer les articles prêts dans `contenu/a-publier/`, nommés `01-titre-court.json`, `02-titre-court.json`… Ils partent dans cet ordre, un par semaine. Le champ `date` n'est pas utile : le script met la date du jour de la publication.
2. Vérifier la file : `python3 outils/publication_auto.py --verifier`.
3. Envoyer sur `main` : `git add -A && git commit -m "Blog : articles en attente" && git push`.

Ce que fait le script le mardi :

- il prend le premier article de la file, lui donne la date du jour et le range dans `contenu/articles/` ;
- il retire son titre de `contenu/a-paraitre.json` (« Prochains articles ») s'il y figure ;
- il regénère le blog et contrôle les liens, puis GitHub envoie le tout sur `main`.

Rien n'est publié si la file est vide, ou si un article a déjà été publié moins de 7 jours avant (par exemple à la main). Si le prochain article ne respecte pas une règle, rien n'est publié et GitHub envoie un e-mail d'échec : corriger l'article, puis relancer depuis l'onglet **Actions** du dépôt, « Article de la semaine », bouton **Run workflow**. Le même bouton permet de publier sans attendre le mardi.

## Champs d'un article

| Champ | Contenu |
| --- | --- |
| `date` | Date de publication, `AAAA-MM-JJ` (pas dans le futur). |
| `date_maj` | Facultatif : date de mise à jour. |
| `slug` | Adresse de l'article : minuscules, chiffres et tirets. Le fichier s'appelle `date-slug.json`. |
| `categorie` | `Sinistres`, `Chantiers`, `Copropriétés`, `Entreprises` ou `Conseils pratiques`. |
| `titre` | Titre affiché (H1). |
| `titre_seo` | Titre de l'onglet et de Google, 60 caractères environ, finit par ` \| WI SERVICES`. |
| `description` | Résumé pour Google, 70 à 160 caractères. |
| `resume` | Résumé affiché sur la page Blog. |
| `visuel` | `surtitre`, `titre` (32 caractères au plus), `sous_titre`, et `icone` facultative : `goutte`, `flamme`, `casque`, `immeuble`, `bureau`, `vitre`, `seau`. |
| `chapo` | Paragraphe d'introduction. |
| `sections` | 3 à 8 sections : `titre` et `paragraphes` (1 à 4). |
| `a_retenir` | Facultatif : encadré « À retenir ». |
| `encart` | Facultatif : `titre` et `texte` du bloc d'appel en bas d'article. |
| `video` | Facultatif : `src`, `poster` et `titre` d'une vidéo verticale affichée après l'introduction (fichiers dans `site/assets/`). |

## Règles de contenu

Le script vérifie automatiquement les règles suivantes :

- au moins 350 mots ;
- « bungalows de chantier », jamais « Algeco » ;
- pas d'amiante, de plomb ni de recherche de fuite : WI SERVICES ne fait pas ces prestations ;
- prise en charge par l'assurance : toujours préciser « selon votre contrat ».

Il reste à respecter soi-même : aucun chiffre, prix ni statistique inventés, et un ton professionnel, concret et utile.
