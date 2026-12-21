# Aether

**Installation pas à pas :** consultez [INSTALLATION.md](INSTALLATION.md).

Aether est une bibliothèque et un lanceur de jeux Windows. L’interface HTML/CSS/JavaScript s’exécute dans une fenêtre native sans bordure via pywebview; Python gère le stockage, le lancement, la détection et les dialogues de fichiers. Les données utilisateur sont toujours placées sous `%APPDATA%\Aether`, y compris quand l’application est installée dans `Program Files`.

## Architecture

```text
aether/
├── app.py                    # Backend Python et fenêtre pywebview
├── web/
│   ├── index.html            # Structure de l’interface
│   ├── styles.css            # Thème glass, composants et mises en page
│   ├── app.js                # Interactions UI et pont JavaScript/Python
│   └── aether-logo.svg       # Logo Aether original
├── scripts/
│   ├── make_icon.py          # Génère assets/aether.ico depuis le dessin SVG
│   └── build_windows.ps1     # Construit installer/Aether.exe
├── installer/
│   ├── Aether.iss            # Projet Inno Setup
│   ├── Aether.exe            # Créé par PyInstaller
│   └── Aether_Setup.exe      # Créé par Inno Setup
├── assets/aether.ico         # Généré par make_icon.py
├── requirements.txt
└── .gitignore
```

## Installer les dépendances et lancer en développement

Depuis PowerShell, dans le dossier du projet :

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
python app.py
```

Installation directe équivalente :

```powershell
pip install "pywebview>=6.2,<7" "pyinstaller>=6.22,<7"
```

Windows utilise Edge WebView2 pour le rendu Chromium de pywebview. Le runtime WebView2 doit être présent sur le PC cible; Windows 10/11 l’a généralement déjà. [Guide d’installation pywebview](https://pywebview.flowrl.com/guide/installation) · [API pywebview](https://pywebview.flowrl.com/guide/api).

## Générer l’icône et Aether.exe

Dans PowerShell à la racine `aether` :

```powershell
python scripts\make_icon.py
python -m PyInstaller --clean --noconfirm --onefile --windowed --noconsole --name Aether --distpath installer --workpath build --icon assets\aether.ico --add-data "web;web" --collect-all webview --collect-submodules clr_loader --hidden-import webview.platforms.winforms app.py
```

L’exécutable autonome se trouve dans `installer\Aether.exe`. `--add-data "web;web"` place les pages et le logo dans le bundle; les bibliothèques nécessaires au backend WebView sont collectées avec PyInstaller. La même construction est disponible via `scripts\build_windows.ps1`.

## Créer l’installeur

Installez Inno Setup 6 depuis son site officiel, puis compilez l’exécutable Aether avant l’installeur :

```powershell
python scripts\make_icon.py
python -m PyInstaller --clean --noconfirm --onefile --windowed --noconsole --name Aether --distpath installer --workpath build --icon assets\aether.ico --add-data "web;web" --collect-all webview --collect-submodules clr_loader --hidden-import webview.platforms.winforms app.py
& "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe" installer\Aether.iss
```

Le résultat est `installer\Aether_Setup.exe`; `installer\Aether.exe` reste disponible à côté. L’installeur demande les droits admin, installe dans `Program Files\Aether`, crée le raccourci Menu Démarrer et propose un raccourci Bureau. La désinstallation retire le programme et la valeur de démarrage Aether; elle conserve la bibliothèque et les réglages personnels dans `%APPDATA%\Aether`.

## Fonctionnalités

- Ajout, édition, suppression, favoris, plateformes, recherche, tri, grille et liste.
- Dépôt d’un fichier `.exe` ou `.lnk` dans la fenêtre pour préremplir le formulaire.
- Jaquettes/fonds locaux ou URLs, état vide illustré et arrière-plan hero réactif.
- Lancement d’exécutables avec arguments, chronométrage du processus suivi et date de session.
- Scan des manifestes Steam et Epic, paramètres d’apparence persistants, préférence de comportement au lancement, démarrage Windows et import/export JSON.
- Fenêtre frameless avec déplacement par la barre supérieure et commandes réduire/agrandir/fermer.

## Limites du suivi

Le chronomètre observe le processus `.exe` qu’Aether lance. Pour un launcher qui quitte dès qu’il a lancé un second processus, le suivi peut s’arrêter à la fin du launcher. Les raccourcis `.lnk` peuvent être lancés par Windows, mais ne fournissent pas toujours un processus enfant observable pour un chronométrage précis. Le scan détecte les installations et métadonnées des manifestes; il ne devine pas toujours l’exécutable principal des jeux Steam.

