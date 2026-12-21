# PRISM

PRISM est une bibliothèque et un lanceur de jeux Windows construits avec Python 3 et PyQt6. Le thème sombre utilise une demande Mica/acrylique Windows et des panneaux translucides. L’application continue à fonctionner avec un rendu sombre standard si l’effet système n’est pas disponible.

## Structure

```text
prism/
├── main.py          # Interface, bibliothèque, lancement, scan et personnalisation
├── requirements.txt # Dépendance Python
├── README.md        # Installation et utilisation
├── settings.json    # Préférences PRISM modifiables depuis l’interface
└── library.json     # Créé automatiquement pour les jeux et statistiques
```

## Installation et lancement

Dans PowerShell, depuis le dossier du projet :

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
python main.py
```

Dépendance : `pip install "PyQt6>=6.7,<7"`.

## Bibliothèque

Ajoutez un jeu avec son titre, son exécutable `.exe`, sa plateforme, sa jaquette et son image de fond. Les jeux se lancent avec **JOUER**. Le temps de jeu est compté jusqu’à la fin du processus lancé par PRISM et enregistré ensuite. Recherche, favoris, plateformes, tri, grille et liste sont inclus.

Le scanner lit les manifestes Steam usuels et les manifestes Epic de `ProgramData`. Steam expose souvent un dossier d’installation plutôt qu’un exécutable : sélectionnez l’exécutable du jeu après le scan. Les chemins d’images sont locaux; les URL ne sont pas téléchargées.

## Apparence / Personnalisation

Le panneau ⚙ permet de régler l’intensité du verre, l’opacité des panneaux, les bordures, les arrondis, l’accent (cyan ou couleur hexadécimale), le thème (Nuit profonde, OLED, Ardoise), le flou et l’assombrissement de l’image hero, l’arrière-plan dynamique, la taille et l’espacement des jaquettes, les informations visibles et les animations. Les préférences sont enregistrées dans `settings.json` à côté du programme.

Les polices Inter et JetBrains Mono sont utilisées si elles sont installées; sinon Windows sélectionne Segoe UI. Le rendu du flou natif varie selon la version de Windows et ses réglages d’effets de transparence.

