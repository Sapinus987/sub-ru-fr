# RU → FR — Sous-titres Twitch en temps réel

Traduit en direct les streams Twitch russes en français, via reconnaissance vocale et traduction automatique, entièrement en local sur ta machine.

---

## Fonctionnalités

- Transcription russe en temps réel via Whisper large-v3
- Traduction automatique ru → fr via Helsinki-NLP
- Overlay sous-titres déplaçable et redimensionnable
- Plusieurs chaînes simultanées
- Aucune donnée envoyée à l'extérieur — 100% local
- Interface graphique simple, aucune ligne de commande nécessaire

---

## Configuration requise

- Windows 10 ou 11
- Python 3.10 ou supérieur — https://www.python.org/downloads/
- GPU NVIDIA avec 8 Go VRAM minimum (RTX 3060 12 Go recommandé)
- Pilotes NVIDIA à jour

---

## Installation

### 1. Cloner le repo

```
git clone https://github.com/Sapinus987/twitch-ru-fr.git
cd twitch-ru-fr
```

### 2. Lancer le script d'installation

Double-cliquer sur `install.bat`

Ce script va automatiquement :
- Créer un environnement virtuel Python
- Installer toutes les dépendances
- Télécharger ffmpeg
- Configurer les chemins NVIDIA CUDA

### 3. Lancer l'application

Double-cliquer sur `lancer.bat`

---

## Utilisation

1. Lancer `lancer.bat`
2. Entrer le nom d'une chaîne Twitch dans le champ (ex: `alinanameli`)
3. Cliquer sur ▶
4. L'overlay de sous-titres apparaît — déplaçable par sa barre de titre, redimensionnable par le coin bas-droit
5. Régler la taille du texte via le slider dans le panneau de contrôle

---

## Structure du projet

```
twitch-ru-fr/
├── subtitles.py       # Application principale
├── lancer.bat         # Lanceur Windows
├── install.bat        # Script d'installation automatique
├── requirements.txt   # Dépendances Python
└── README.md          # Ce fichier
```

---

## Langues supportées

Actuellement : Russe → Français

Prochainement : Anglais → Français, et autres langues

---

## Licence

MIT License — libre d'utilisation, de modification et de distribution.

---

## Auteur

[Sapinus987](https://github.com/Sapinus987)
