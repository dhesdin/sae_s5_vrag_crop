# V-CROP RAG

SAE V-CROP RAG - recherche d'images par éléments constitutifs.

Un utilisateur tape une requête comme « un mètre ruban » et récupère les
images du dataset qui contiennent cet élément, même s'il ne s'agit pas du
sujet principal de la photo.

Une recherche d'image classique capture surtout l'ambiance globale d'une
photo. Ici, un modèle de vision (VLM) décompose chaque image en éléments
(sujet principal, décor, objets avec couleur et état), et **chaque élément
est vectorisé séparément**. Un détail suffit donc à retrouver une image.

```text
Indexation : image → VLM (description JSON) → 1 embedding par élément → ChromaDB
Recherche  : texte → embedding → comparaison dans ChromaDB → images classées
```

Documentation complète : **https://dhesdin.github.io/sae_s5_vrag_crop/**

## Démarrage rapide

Avec Git et Docker installés (voir [Prérequis](#prérequis)), sur le réseau de l'IUT :

```bash
git clone https://github.com/dhesdin/sae_s5_vrag_crop.git
cd sae_s5_vrag_crop
docker compose up --build -d
```

Ouvrir http://localhost:8080, cliquer sur **Indexer** (une seule fois, de
26 minutes à 1 heure pour les 30 images), puis rechercher.

## Prérequis

Choisir d'abord son mode de lancement, puis installer uniquement ce qu'il demande :

| Logiciel | Avec Docker (recommandé) | Sans Docker (développement) |
|---|---|---|
| Git | oui | oui |
| Docker avec Compose v2 | oui | non |
| Python >= 3.10 (3.12 conseillé, version de la CI) | non | oui |
| Node.js 22 (>= 22.18) ou >= 24.12, avec npm | non | oui |
| Make | non | Linux / macOS seulement |

Les modèles d'IA demandent en plus **l'un des deux** :

- le réseau de l'IUT (serveur Ollama de l'IUT, rien à installer) ;
- un Ollama local >= 0.12.7 : environ 7 Go de modèles à télécharger, GPU
  conseillé (voir [Configuration](#configuration)).

### Windows (PowerShell)

`winget` est fourni avec Windows 11 :

```powershell
winget install -e --id Git.Git

# Avec Docker
winget install -e --id Docker.DockerDesktop

# Sans Docker
winget install -e --id Python.Python.3.12
winget install -e --id OpenJS.NodeJS.LTS
```

Fermer puis rouvrir le terminal après l'installation. Docker Desktop utilise
WSL2 : s'il le réclame, lancer `wsl --install` en administrateur et redémarrer.

Make n'est pas nécessaire sous Windows : le `Makefile` ne fonctionne que sous
Linux, macOS ou WSL2, les commandes PowerShell équivalentes sont données à
chaque étape.

### Linux (Debian / Ubuntu) et WSL2

```bash
sudo apt update
sudo apt install -y git curl

# Avec Docker (Docker Engine + Compose v2)
curl -fsSL https://get.docker.com | sudo sh
sudo usermod -aG docker $USER

# Sans Docker
sudo apt install -y make python3 python3-venv
curl -fsSL https://deb.nodesource.com/setup_24.x | sudo -E bash -
sudo apt install -y nodejs
```

- Fermer puis rouvrir la session après `usermod`, pour utiliser Docker sans `sudo`.
- Autre distribution : https://docs.docker.com/engine/install/ et
  https://nodejs.org/en/download.
- WSL2 avec Docker Desktop : ne pas installer Docker Engine, activer
  l'intégration WSL dans les réglages de Docker Desktop.
- WSL2 : cloner le dépôt dans le dossier Linux (`~`), pas dans `/mnt/c`.

### macOS

Installer les outils de base (`xcode-select --install` fournit Git et Make),
puis [Docker Desktop](https://docs.docker.com/desktop/setup/install/mac-install/)
ou [Python](https://www.python.org/downloads/) et [Node.js](https://nodejs.org/en/download).

### Vérifier

```bash
git --version
docker compose version   # avec Docker
python3 --version        # sans Docker (Windows : py -3.12 --version)
node --version           # sans Docker
```

## Installation

### 1. Cloner le dépôt

```bash
git clone https://github.com/dhesdin/sae_s5_vrag_crop.git
cd sae_s5_vrag_crop
```

**Avec Docker, c'est tout** : passer à [Configuration](#configuration).

### 2. Installer l'environnement Python (sans Docker)

Linux / macOS / WSL2 :

```bash
make setup
source .venv/bin/activate
```

Windows (PowerShell) :

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python -m pip install --upgrade pip
.\.venv\Scripts\python -m pip install -e ".[dev]"
.\.venv\Scripts\Activate.ps1
```

Si PowerShell refuse d'exécuter `Activate.ps1`, lancer d'abord
`Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` (valable pour ce
terminal uniquement).

Dans les deux cas, cela crée `.venv/` et installe le projet en mode éditable
avec les dépendances de développement. Le venv est à réactiver dans chaque
nouveau terminal.

### 3. Installer le front (sans Docker)

```bash
cd frontend
npm ci
cd ..
```

### 4. Vérifier l'installation (sans Docker)

Ni réseau IUT ni Ollama nécessaires :

```bash
python -m pytest tests/ -q
```

## Configuration

**Sur le réseau de l'IUT, il n'y a rien à faire** : sans fichier `.env`, les
valeurs par défaut de `src/v_crop_rag/config.py` s'appliquent.

Pour changer une valeur, créer un `.env` à la racine (commande valable aussi
dans PowerShell) :

```bash
cp .env.example .env
```

> **Attention** : `.env.example` contient une adresse factice
> (`http://10.X.X.X:XXXX`). Il faut la remplacer, ou supprimer la ligne
> `VCROP_OLLAMA_URL` pour garder le serveur de l'IUT. Sinon Ollama est
> injoignable.

| Variable | Rôle | Valeur par défaut |
|---|---|---|
| `VCROP_OLLAMA_URL` | adresse du serveur Ollama | serveur de l'IUT (réseau IUT uniquement) |
| `VCROP_VLM_MODEL` | modèle de vision | `qwen3-vl:8b-instruct` |
| `VCROP_EMBEDDING_MODEL` | modèle d'embedding | `embeddinggemma:latest` |
| `VCROP_VLM_TEMPERATURE` | température du VLM, de 0 à 1 (0 = déterministe) | `0` |
| `VCROP_VLM_THINK` | mode thinking du VLM (`true` ou `false`) ; `qwen3-vl:8b-instruct` ne le permet pas | `false` |
| `VCROP_VLM_NUM_PREDICT` | nombre maximal de tokens générés par le VLM pour une image (garde-fou contre une boucle) | `1500` |
| `VCROP_SEARCH_TIMEOUT_S` | délai d'attente d'Ollama pour une recherche, en secondes | `10` |
| `VCROP_INDEXING_TIMEOUT_S` | délai d'attente d'Ollama pour décrire une image, en secondes | `300` |
| `VCROP_ELEMENTS_PER_IMAGE` | éléments demandés à Chroma par image voulue (`k ×` cette valeur) | `10` |
| `VCROP_MAX_QUERY_LENGTH` | nombre de caractères de la requête gardés avant l'embedding | `100` |
| `VCROP_LABEL_BONUS` | distance retirée à un objet dont le label est dans la requête (0 = classement vectoriel seul) | `0.1` |
| `VCROP_MIN_SIMILARITY` | aucune image renvoyée si même l'élément le plus proche est sous ce score (-1 à 1 ; -1 = pas de seuil) | `0.6` |

Changer de modèle d'embedding oblige à tout réindexer : les vecteurs de deux
modèles ne sont pas comparables.

### Utiliser un Ollama local (hors réseau IUT)

1. Installer Ollama : `winget install -e --id Ollama.Ollama` sous Windows,
   `curl -fsSL https://ollama.com/install.sh | sh` sous Linux,
   https://ollama.com/download sous macOS.
2. Télécharger les modèles :

   ```bash
   ollama pull qwen3-vl:8b-instruct
   ollama pull embeddinggemma:latest
   ```

3. Dans `.env`, mettre `VCROP_OLLAMA_URL=http://localhost:11434` sans Docker,
   ou `http://host.docker.internal:11434` avec Docker Desktop. Docker sous
   Linux demande un réglage de plus :
   [voir la documentation](https://dhesdin.github.io/sae_s5_vrag_crop/technique/deploiement/#adresse-dollama).

### Tester l'accès aux modèles (sans Docker)

Depuis la racine du dépôt, venv activé :

```bash
python scripts/manual_vlm_test.py
```

Le premier appel peut dépasser le délai de 60 s, le temps que le modèle se
charge : relancer la commande.

## Lancer l'application

### Avec Docker Compose (recommandé)

Sous Windows et macOS, Docker Desktop doit être ouvert. Depuis la racine du
dépôt :

```bash
docker compose up --build -d
```

| Service | Adresse |
|---|---|
| Interface web (`frontend`) | http://localhost:8080 |
| API (`backend`) | http://localhost:8000 (documentation : http://localhost:8000/docs) |

| Commande | Effet |
|---|---|
| `docker compose ps` | affiche l'état des conteneurs |
| `docker compose logs -f backend` | suit les journaux du backend (`Ctrl+C` pour quitter) |
| `docker compose up -d --force-recreate backend` | applique une modification du `.env` |
| `docker compose down` | arrête et supprime les conteneurs |

- Le code est copié dans l'image au build : après une modification du code,
  relancer `docker compose up --build -d`.
- `data/` est monté en volume (l'index `data/chroma` est conservé entre deux
  lancements) et `dataset/` en lecture seule (une image ajoutée sur la
  machine est visible sans rebuild).

### Sans Docker

Deux terminaux, ouverts à la racine du dépôt.

Terminal 1, backend (API sur http://localhost:8000), venv activé :

```bash
python -m backend.main
```

Terminal 2, front (http://localhost:5173) :

```bash
cd frontend
npm run dev
```

## Utilisation

### 1. Indexer les images (obligatoire avant la première recherche)

L'index n'est pas versionné : après un clone, il faut le créer une fois.
Cliquer sur **Indexer** en haut à droite de l'interface, ou lancer le script
(sans Docker, venv activé) :

```bash
python scripts/manual_dataset_index.py
```

- Durée pour les 30 images sur le serveur de l'IUT : de 26 minutes à 1 heure
  selon les essais.
- L'index est écrit dans `data/chroma`. Relancer est sans risque : les images
  déjà indexées sont sautées, une indexation interrompue reprend.
- Pour repartir de zéro, arrêter l'application et supprimer `data/chroma`.

`dataset/` contient 30 images libres de droit récupérées manuellement. Pour
en ajouter, y copier des fichiers `.jpg`, `.jpeg` ou `.png` puis réindexer.

### 2. Rechercher

Taper une requête dans l'interface, par exemple « un vélo bleu ».

Par l'API ou depuis Python : [utilisation pour les développeurs](https://dhesdin.github.io/sae_s5_vrag_crop/technique/utilisation-developpeur/#rechercher-en-ligne-de-commande).

### 3. Évaluer la recherche (facultatif, sans Docker)

Lance 10 requêtes d'évaluation sur l'index :

```bash
python scripts/manual_eval_search.py
```

Dernière évaluation (novembre 2026) : une image attendue dans le top 3 pour
9 requêtes sur 10, en moins de 0,3 s par requête après la première. Détail et
limites : [essais et mesures](https://dhesdin.github.io/sae_s5_vrag_crop/technique/essais/).

## Commandes de développement

Venv installé (voir [Installation](#installation)). Sous Windows, activer le
venv et utiliser la colonne de droite :

| Linux / macOS / WSL2 | Description | Windows (PowerShell) |
|---|---|---|
| `make help` | Liste les commandes disponibles | - |
| `make setup` | Crée le venv et installe les dépendances | voir Installation |
| `make test` | Lance les tests unitaires | `python -m pytest tests/ -q` |
| `make lint` | Vérifie le code | `ruff check .` puis `ruff format --check .` |
| `make format` | Reformate le code | `ruff format .` |
| `make clean` | Supprime les caches Python, pytest et Ruff | - |

Les 206 tests (14/12/2026) n'appellent jamais le vrai serveur : le service est
testé avec de faux modèles et un faux index asynchrones.

## Dépannage

| Symptôme | Solution |
|---|---|
| « Serveur Ollama injoignable » | Vérifier le réseau de l'IUT, ou `VCROP_OLLAMA_URL` dans `.env` |
| « Index de recherche absent » | Lancer l'indexation |
| `make` en erreur sous Windows | Utiliser les commandes PowerShell |
| `Cannot connect to the Docker daemon` | Démarrer Docker Desktop (ou le service Docker sous Linux) |

Autres cas : [dépannage technique](https://dhesdin.github.io/sae_s5_vrag_crop/technique/utilisation-developpeur/#depannage)
et [FAQ utilisateur](https://dhesdin.github.io/sae_s5_vrag_crop/utilisateur/faq/).

## Stack

- **Cœur IA (Bloc A)** : Python 3.10+, Pydantic v2, asyncio, pytest, Ruff
- **Infrastructure & données (Bloc B)** : Ollama (VLM `qwen3-vl:8b-instruct`, embedding `embeddinggemma:latest`), httpx, ChromaDB
- **Interface & livraison (Bloc C)** : Vue 3, Vite, Pinia, FastAPI, Docker / Docker Compose
- **Documentation & CI** : MkDocs Material, GitHub Actions

Les modèles tournent sur le serveur Ollama de l'IUT (ou un Ollama local) : aucun service cloud.

## Structure du dépôt

```text
.
├── src/v_crop_rag/
│   ├── ollama_client/      # adaptateurs Ollama (VLM, embedding, wrapper IUT)
│   ├── storage/            # index vectoriel (interface + ChromaDB)
│   ├── service/            # schéma, prompt, parsing, loader, indexation et recherche (core.py)
│   └── config.py           # variables VCROP_* lues depuis .env, constantes de recherche
├── tests/                  # tests unitaires pytest (faux modèles, sans réseau)
├── dataset/                # 30 images de démonstration + ground_truth.json
├── scripts/                # essais manuels sur le vrai serveur (VLM, indexation, évaluation)
├── data/chroma/            # index ChromaDB créé par l'indexation (non versionné)
├── documentation/          # sources du site MkDocs
├── docs/                   # journaux de bord, suivi de sprint, sorties des essais (docs/essais/)
├── backend/                # API FastAPI (recherche, indexation, images du dataset)
├── frontend/               # interface web Vue 3 / Vite
├── docker/                 # conteneurisation (Bloc C)
└── .github/workflows/      # CI (lint + tests) et déploiement de la doc
```

Flux : dataset → VLM (description JSON) → parsing → embedding par élément
→ ChromaDB → recherche texte → images. Détail : [architecture](https://dhesdin.github.io/sae_s5_vrag_crop/technique/architecture/).

## Équipe

| Membre | Bloc | Responsabilité |
|---|---|---|
| DHESDIN Valentin | A - Perception & Retrieval | Schéma JSON, prompt VLM, parsing, indexation, recherche, dataset, CI (`service/`, `dataset/`, `.github/workflows/`) |
| GOBFERT Frédéric | B - Infra & données | Adaptateurs Ollama VLM/embedding, stockage vectoriel ChromaDB (`ollama_client/`, `storage/`) |
| LEVITRE Mathys | C - Interface & livraison | Interface web, API, Docker, Docker Compose (`frontend/`, `docker/`, `docker-compose.yml`) |

Règle entre blocs : l'interface et l'API n'appellent que les fonctions de
service du Bloc A, et le Bloc A n'utilise le Bloc B qu'à travers ses
interfaces abstraites (`BaseVLM`, `BaseEmbedding`, `BaseVectorIndex`).

Répartition détaillée : `docs/COMMON_REPORT.md`.

## Conventions

- **Langue** : code, noms et commentaires en anglais ; contenu métier
  (prompts, valeurs extraites par le VLM, requêtes utilisateur) en français.
- **Python** : typage systématique, Pydantic pour toute donnée qui traverse
  une frontière de module (VLM → parsing → stockage).
- **Git** : une branche par tâche, `make format`, `make lint` et `make test` (ou équivalents Windows) avant push,
  merge sur `main` après vérification, commits en anglais.
- **Tests** : chaque module a ses tests unitaires ; les scripts qui
  nécessitent le serveur Ollama réel (`scripts/manual_*.py`) restent
  séparés des tests `pytest`, et leurs sorties sont versionnées dans
  `docs/essais/`.

## Documentation

- Site MkDocs (GitHub Pages) : https://dhesdin.github.io/sae_s5_vrag_crop/
- Sources du site : `documentation/` (utilisateur + technique)
- Journaux de bord et suivi de sprint : `docs/`

Prévisualisation locale :

```bash
pip install -e ".[docs]"
mkdocs serve
```

## Liens utiles

- [gitingest](https://gitingest.com/dhesdin/sae_s5_vrag_crop) - résumé du repo condensé, utile pour donner du contexte à un LLM rapidement
- [gitdiagram](https://gitdiagram.com/dhesdin/sae_s5_vrag_crop) - diagramme d'architecture généré automatiquement à partir du code
