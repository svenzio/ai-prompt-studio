# AI Prompt Studio (Python · JavaScript · IA Générative)

Prototype d'application web conçu pour tester et industrialiser des cas d'usage d'**IA générative** (synthèse opérationnelle, extraction d'actions, documentation technique, reformulation) avec un **backend API REST en Python** et une **interface JavaScript**.

## Architecture & Fonctionnalités

- **Backend Python (`server.py`)** : API REST JSON (`/api/templates`, `/api/generate`, `/api/history`) avec bibliothèque standard Python uniquement.
- **Frontend JavaScript (`static/app.js`)** : sélection de templates de prompts, prévisualisation du prompt envoyé, affichage du résultat, copie en un clic et historique en direct via `fetch()`.
- **Intégration LLM flexible & sécurisée** : connexion à tout service compatible OpenAI via la variable d'environnement `OPENAI_API_KEY` (aucune clé dans le code), avec **mode démo local** automatique si aucune clé n'est définie.
- **Traçabilité SQLite** : enregistrement des essais (date, template, mode, résultat) pour faciliter les tests et la validation.
- **Tests unitaires** (`test_server.py`) vérifiant la construction des prompts, la génération locale et la persistance SQLite.

## Prérequis

Python 3.10+ (aucune dépendance externe requise).

## Utilisation

```bash
# Lancer le prototype en mode démo local
python server.py
# Puis ouvrir http://127.0.0.1:8000

# Optionnel : brancher un service LLM compatible OpenAI
# Windows PowerShell :
$env:OPENAI_API_KEY="votre_cle_api"
python server.py

# Lancer les tests unitaires
python -m unittest test_server.py -v
```

## Structure du projet

```text
ai-prompt-studio/
├── server.py           # API REST Python, templates de prompts, client LLM & SQLite
├── test_server.py      # Tests unitaires
├── static/
│   ├── index.html      # Interface web du prototype
│   ├── app.js          # Appels API fetch() et interactions UI
│   └── style.css       # Mise en page épurée
├── requirements.txt
├── .gitignore
└── README.md
```
