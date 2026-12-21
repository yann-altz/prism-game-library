# Aether — lanceur de jeux PC

Aether rassemble une bibliothèque locale, les filtres par plateforme et le lancement de jeux Windows dans une interface glassmorphism. Le code est dans [`aether/`](aether/README.md).

## Guide d’installation Windows

### Prérequis

- Windows 10 ou Windows 11.
- Python 3 (pour construire depuis les sources).
- Le runtime Microsoft Edge WebView2, utilisé par pywebview. Il est souvent déjà présent sur Windows 10/11; au besoin, installez-le depuis la [page officielle WebView2](https://developer.microsoft.com/microsoft-edge/webview2/).

> Le dépôt contient les sources, mais ne propose pas encore de fichier `Aether_Setup.exe` téléchargeable. Les commandes ci-dessous construisent l’application et l’installeur sur votre PC.

### 1. Récupérer le projet

Depuis PowerShell :

```powershell
git clone https://github.com/yann-altz/prism-game-library.git
cd prism-game-library\aether
```

### 2. Construire l’application autonome

Créez un environnement Python local et installez les dépendances :

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Générez l’icône Windows, puis compilez l’application :

```powershell
.\.venv\Scripts\python.exe scripts\make_icon.py
.\.venv\Scripts\python.exe -m PyInstaller --clean --noconfirm --onefile --windowed --noconsole --name Aether --distpath installer --workpath build --icon assets\aether.ico --add-data "web;web" --collect-all webview --collect-submodules clr_loader --hidden-import webview.platforms.winforms app.py
```

L’exécutable portable se trouve ici : **`installer\Aether.exe`**. Lancez-le par double-clic; il n’a pas besoin d’être installé. La bibliothèque et les préférences seront enregistrées dans `%APPDATA%\Aether`.

### 3. Créer l’installeur Windows (facultatif)

Installez [Inno Setup 7](https://jrsoftware.org/isdl.php) depuis le site officiel. Depuis le dossier `aether`, compilez ensuite le script d’installation :

```powershell
& "${env:ProgramFiles}\Inno Setup 7\ISCC.exe" installer\Aether.iss
```

Le fichier **`installer\Aether_Setup.exe`** sera créé à côté de `Aether.exe`. Lancez-le et suivez l’assistant pour installer Aether dans `Program Files`, ajouter un raccourci au menu Démarrer et, si vous le choisissez, créer un raccourci Bureau. La désinstallation retire l’application et conserve les données personnelles dans `%APPDATA%\Aether`.

### Lancer depuis Python sans compiler

Pour démarrer directement depuis les sources :

```powershell
.\.venv\Scripts\python.exe app.py
```

## Utilisation

Utilisez **Ajouter un jeu** pour renseigner un titre, un exécutable ou raccourci, des arguments facultatifs, la plateforme, la jaquette et le fond. Vous pouvez aussi déposer un fichier `.exe` ou `.lnk` dans la fenêtre. Le bouton **Scanner Steam / Epic** importe les jeux repérés dans leurs manifestes; certains jeux Steam nécessitent de choisir leur exécutable avec **Modifier**.

Le panneau **Paramètres** permet de personnaliser le verre, les couleurs, la bibliothèque, le comportement au lancement et le démarrage Windows. Les bibliothèques peuvent être exportées ou importées en JSON.

## Fichiers du projet

- [Guide technique et fonctionnalités](aether/README.md)
- [Backend Python](aether/app.py)
- [Logo Aether SVG](aether/web/aether-logo.svg)
- [Script de génération de l’icône ICO](aether/scripts/make_icon.py)
- [Script Inno Setup](aether/installer/Aether.iss)

