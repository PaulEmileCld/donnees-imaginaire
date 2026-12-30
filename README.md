# donnees-imaginaire

//DATA For cartographie

# Données de l'imaginaire

Collecte des associations libres de JeuxDeMots (LIRMM, données CC0) autour des mots de Gilbert Durand, pour la cartographie de l'imaginaire.

- `collecte/mots_durand.txt` : liste des mots de départ.
- `reperage/` : premier passage, qui lit la description des fichiers disponibles.

## Types de liens (`resultats_types/`)

`collecte/types_jdm.py` récupère, pour les 30 000 mots de la carte par l'usage, les liens typés de JeuxDeMots qui relient deux mots de la liste : générique (« chien » → « animal »), spécifique, partie, tout, contraire, synonyme, lieu, caractéristique, cause, conséquence, co-hyponyme, etc. (23 types, voir `TYPES` dans le script).

- `resultats_types/types.csv.gz` : Source, Target, Type, Weight.
- `resultats_types/etat.json` : où en est la collecte, et le nombre de liens par type.

Une requête par mot, une toutes les 1,2 s : il faut environ 10 h, en deux ou trois passages de 5 h (le workflow `types.yml` reprend toutes les 6 h jusqu'au fichier `TERMINE`). Sert au miroir du jeu « Au fil des mots » de l'Observatoire de l'imaginaire.
