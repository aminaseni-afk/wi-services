# Site WI SERVICES – wiservices.fr

Site de WI SERVICES, entreprise de nettoyage professionnel à Marseille. Il est hébergé sur Netlify : chaque envoi (push) sur la branche `main` met le site en ligne automatiquement.

**Attention aux crédits Netlify (offre gratuite).** Chaque mise en ligne consomme 15 crédits sur les 300 du mois. Si les crédits sont épuisés, Netlify met le site en pause jusqu'au mois suivant. Il faut donc regrouper les changements : une mise en ligne par semaine au plus.

## Organisation

| Dossier ou fichier | Rôle |
| --- | --- |
| `site/` | Les fichiers publiés : pages, images, vidéo, polices. |
| `contenu/articles/` | Les articles du blog, un fichier JSON par article. |
| `contenu/a-paraitre.json` | Les sujets annoncés dans « Prochains articles » sur la page Blog. |
| `outils/publier.py` | Génère les pages du blog, la page Blog et le plan du site (`site/sitemap.xml`). |
| `outils/modeles/` | En-têtes, pied de page et blocs communs utilisés par le script. |
| `netlify.toml` | Indique à Netlify de publier le dossier `site/`. |

Ne modifiez pas à la main `site/blog/` ni `site/sitemap.xml` : ils sont recréés par le script.

## Publier un article

1. Créer `contenu/articles/AAAA-MM-JJ-titre-court.json` en partant d'un article existant.
2. Lancer `python3 outils/publier.py --verifier`. Le script refuse de générer si une règle n'est pas respectée et dit quoi corriger.
3. Envoyer sur `main` : `git add -A && git commit -m "Blog : ..." && git push`.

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
