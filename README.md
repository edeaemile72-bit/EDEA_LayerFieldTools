# EDEA_LayerFieldTools

Plugin QGIS utilitaire et léger, sans dépendance externe (uniquement PyQGIS / PyQt5,
déjà fournis avec QGIS).

## Objectif

Depuis une seule boîte de dialogue, ce plugin permet de :

1. **Charger une couche depuis un fichier et la prévisualiser** avant de l'ajouter à
   la vue : champs, nombre d'entités et type de géométrie s'affichent d'abord, l'ajout
   au projet reste une action volontaire et séparée.
2. **Inspecter les champs** (nom + type) de n'importe quelle couche vecteur déjà chargée
   dans le projet QGIS.
3. **Copier les champs** (sélection ou totalité) dans le presse-papiers, au format
   `nom [tabulation] type`, pour coller directement dans Excel/Bloc-notes.
4. **Supprimer un ou plusieurs champs** sélectionnés dans la table, avec confirmation
   préalable (action irréversible).
5. **Ajouter un nouveau champ** à cette couche (Texte, Entier, Entier long, Décimal,
   Booléen, Date), avec validation de base (nom non vide, pas de doublon, couche
   éditable).
6. **Activer/désactiver les étiquettes** sur la couche, choisir le champ à afficher,
   la taille de police et une couleur unique (avec un contour blanc automatique pour
   la lisibilité).
7. **Couleur différente par valeur du champ** (optionnel) : attribuer une couleur
   distincte à chaque valeur du champ d'étiquette (ex. une couleur par type de
   canalisation), via un étiquetage basé sur des règles, avec palette générée
   automatiquement et ajustable valeur par valeur.
8. Consulter une **aide intégrée** (mode d'emploi + lien vers le dépôt) via le bouton
   « Aide » de la boîte de dialogue.

## Installation

### Depuis un fichier ZIP (recommandé)

1. Dans QGIS : `Extensions > Gérer et installer les extensions > Installer depuis un ZIP`
2. Sélectionner `EDEA_LayerFieldTools.zip`
3. Cliquer sur « Installer le plugin »
4. Vérifier qu'il est bien coché/activé dans l'onglet « Installés »

### Manuellement

Copier le dossier `EDEA_LayerFieldTools/` dans le répertoire des plugins QGIS :

- Linux : `~/.local/share/QGIS/QGIS3/profiles/default/python/plugins/`
- Windows : `%APPDATA%\QGIS\QGIS3\profiles\default\python\plugins\`
- macOS : `~/Library/Application Support/QGIS/QGIS3/profiles/default/python/plugins/`

Puis activer le plugin dans `Extensions > Gérer et installer les extensions > Installés`.

## Utilisation

1. Ouvrir le plugin via l'icône de la barre d'outils ou le menu
   `Extensions > EDEA Layer Field Tools`.
2. **Charger et prévisualiser un fichier** (optionnel) : cliquer sur « Parcourir… »,
   choisir un fichier vecteur (.shp, .gpkg, .geojson, .kml, .gml, .tab, .mif). Si le
   fichier contient plusieurs couches (ex. GeoPackage), les sélectionner une à une
   dans la liste déroulante « Couche dans le fichier » pour les examiner. Les champs,
   le nombre d'entités et le type de géométrie s'affichent automatiquement. Cliquer
   sur « Ajouter cette couche à la vue » pour la charger dans le projet, ou
   « Annuler l'aperçu » pour l'ignorer sans rien ajouter.
3. Choisir une couche dans le menu déroulant (liste des couches vecteur chargées
   dans le projet courant). Cliquer sur « Actualiser » si une couche vient d'être
   ajoutée au projet.
4. La table affiche automatiquement les champs (nom, type) de la couche sélectionnée.
5. **Copier des champs** : sélectionner une ou plusieurs lignes (clic, Ctrl+clic ou
   Maj+clic), puis cliquer sur « Copier les champs » ou faire `Ctrl+C` avec la table
   active. Sans sélection, tous les champs sont copiés.
6. **Supprimer des champs** : sélectionner une ou plusieurs lignes, puis cliquer sur
   « Supprimer le(s) champ(s) sélectionné(s) ». Une confirmation est demandée avant
   toute suppression (action irréversible, la couche doit être éditable).
7. **Ajouter un champ** : saisir un nom, choisir un type (et une longueur pour le
   type Texte), puis cliquer sur « Ajouter le champ ». La couche doit être éditable
   (formats en lecture seule refusés avec message explicite).
8. **Étiquettes** : cocher « Afficher les étiquettes », choisir le champ source, la
   taille de police et la couleur unique (bouton « Couleur unique »), puis cliquer
   sur « Appliquer les étiquettes ».
9. **Couleur par valeur** (optionnel) : cocher « Couleur différente par valeur du
   champ », cliquer sur « Charger les valeurs du champ » (liste les valeurs distinctes
   de la couche, limitée aux 30 premières), ajuster les couleurs proposées en cliquant
   sur chaque pastille, puis cliquer sur « Appliquer les étiquettes ». Les valeurs non
   listées utilisent la couleur unique par défaut.
10. **Aide** : bouton dédié en bas de la fenêtre, avec rappel du mode d'emploi et lien
    vers le dépôt du projet.

## Limites connues (v0.1.0)

- L'ajout de champ nécessite une couche éditable.
- Le placement des étiquettes est fixé à `OverPoint` (adapté aux couches ponctuelles).
- La coloration par valeur affiche au maximum les 30 premières valeurs distinctes
  (au-delà, un message prévient l'utilisateur ; les valeurs non listées utilisent la
  couleur unique par défaut).
- La sélection d'une couche précise dans un fichier multi-couches (ex. GeoPackage)
  nécessite QGIS ≥ 3.22 ; sur des versions plus anciennes, le fichier est chargé
  directement (généralement la première couche du conteneur).
- Le format CSV n'est pas géré par l'aperçu (nécessite un fournisseur dédié avec
  options de délimiteur) — utiliser « Ajouter une couche de texte délimité » de QGIS.

## Auteur

Dr EDEA O. Emile

## Licence

Ce plugin est distribué sous licence **GNU General Public License v2.0 ou ultérieure**
(GPL-2.0-or-later), compatible avec la licence de QGIS. Voir le fichier `LICENSE`
à la racine du dépôt pour le texte complet.

## Dépôt et signalement de bug

Voir le champ `repository` / `tracker` de `metadata.txt`, ou directement la page du
dépôt GitHub du projet.
