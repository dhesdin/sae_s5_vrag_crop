# Utilisation pour les développeurs

Cette page regroupe ce qui sert à travailler sur le code : installation de
l'environnement Python, scripts, appels à l'API et aux fonctions. Pour
utiliser l'application, voir le [manuel utilisateur](../utilisateur/index.md).

## Environnement Python

Prérequis : Python 3.10 ou plus récent (la CI tourne en 3.12), `make` et
`git`. Les tests unitaires n'ont besoin ni du réseau ni d'Ollama : ils
utilisent de faux modèles.

=== "Linux / macOS / WSL2"

    ```bash
    git clone https://github.com/dhesdin/sae_s5_vrag_crop.git
    cd sae_s5_vrag_crop
    make setup
    source .venv/bin/activate
    ```

=== "Windows (PowerShell)"

    ```powershell
    git clone https://github.com/dhesdin/sae_s5_vrag_crop.git
    cd sae_s5_vrag_crop
    py -3.12 -m venv .venv
    .\.venv\Scripts\python -m pip install --upgrade pip
    .\.venv\Scripts\python -m pip install -e ".[dev]"
    .\.venv\Scripts\Activate.ps1
    ```

Les deux créent `.venv/` et installent le projet en mode éditable avec les
dépendances de développement. Le `Makefile` ne fonctionne pas sous Windows :
y lancer directement `python -m pytest tests/ -q`, `ruff check .` et
`ruff format .`, venv activé.

| Commande | Effet |
|---|---|
| `make test` | Tests unitaires (`pytest tests/ -q`) |
| `make lint` | `ruff check` puis `ruff format --check` |
| `make format` | Reformate le code avec Ruff |
| `make clean` | Supprime les caches Python, pytest et Ruff |

## Configuration

La configuration est lue dans `src/v_crop_rag/config.py`, depuis des
variables d'environnement ou un fichier `.env` à la racine
(`cp .env.example .env`).

| Variable | Rôle | Valeur par défaut |
|---|---|---|
| `VCROP_OLLAMA_URL` | Adresse du serveur Ollama | serveur de l'IUT |
| `VCROP_VLM_MODEL` | Modèle de vision | `qwen3-vl:8b-instruct` |
| `VCROP_EMBEDDING_MODEL` | Modèle d'embedding | `embeddinggemma:latest` |
| `VCROP_VLM_TEMPERATURE` | Température du VLM, entre 0 et 1 (0 = même image, même description) | `0` |
| `VCROP_VLM_THINK` | Mode thinking du VLM, `true` ou `false` (`true` est refusé par `qwen3-vl:8b-instruct`, HTTP 400) | `false` |
| `VCROP_SEARCH_TIMEOUT_S` | Délai d'attente d'Ollama pour une recherche (secondes, > 0) | `10` |
| `VCROP_INDEXING_TIMEOUT_S` | Délai d'attente d'Ollama pour décrire une image (secondes, > 0) | `300` |
| `VCROP_ELEMENTS_PER_IMAGE` | Éléments demandés à Chroma par image voulue, `k ×` cette valeur (entier ≥ 1) | `10` |
| `VCROP_MAX_QUERY_LENGTH` | Caractères de la requête gardés avant l'embedding (entier ≥ 1) | `100` |
| `VCROP_LABEL_BONUS` | Distance retirée à un objet dont le label est un mot de la requête (nombre ≥ 0 ; 0 = classement vectoriel seul) | `0.1` |

Une valeur invalide (texte, nombre négatif, `2.5` pour un entier) arrête le
backend au démarrage avec le nom de la variable dans le message d'erreur.

!!! warning "Adresse factice dans `.env.example`"
    `.env.example` contient `VCROP_OLLAMA_URL=http://10.X.X.X:XXXX`, une
    adresse à remplacer. Copié tel quel, le fichier rend Ollama injoignable.

!!! warning "Changer de modèle d'embedding"
    Les vecteurs de deux modèles différents ne sont pas comparables. Si
    `VCROP_EMBEDDING_MODEL` change, il faut supprimer l'index et tout
    réindexer.

Pour un Ollama local (version 0.12.7 ou plus récente, environ 7 Go de
modèles, GPU conseillé) :

```bash
ollama pull qwen3-vl:8b-instruct
ollama pull embeddinggemma:latest
# puis dans .env : VCROP_OLLAMA_URL=http://localhost:11434
```

`localhost` convient aux scripts lancés sur la machine, pas au backend lancé
par Docker Compose : dans un conteneur, `localhost` désigne le conteneur
lui-même (voir [Déploiement applicatif](deploiement.md#adresse-dollama)).
Les variables sont fixées à la création du conteneur : après un changement
du `.env`, lancer `docker compose up -d --force-recreate backend`. Pour voir
la valeur reçue :

```bash
docker compose exec backend sh -c 'echo $VCROP_OLLAMA_URL'
```

## Indexer en ligne de commande

Le bouton « Indexer » de l'interface appelle `POST /indexing/`. Le script
fait la même chose hors de l'application :

```bash
python scripts/manual_dataset_index.py
```

Il liste les images de `dataset/` (`.jpg`, `.jpeg`, `.png`), saute celles qui
sont déjà indexées, et écrit l'index ChromaDB dans `data/chroma`
(collection `crop_embeddings`). Il affiche une ligne par image puis un
bilan :

```text
beach_0.jpg indexed in 49.4 seconds
...
Indexed: 30
Skipped (already indexed): 0
Failed: []
Total time: 1552.6 seconds
```

Durées mesurées sur le serveur de l'IUT : 51,8 s par image en moyenne à
température 1 (essai 3, sortie dans `docs/essais/essai-3-index-dataset.md`,
qui date d'avant la ligne `Skipped`), 123,9 s par image à température 0
depuis le bouton (essai 10). Voir [Essais et mesures](essais.md).

Une image est considérée comme indexée quand son entrée `nom:main` existe.
Cette entrée est écrite en dernier : une image coupée au milieu de
l'écriture est réindexée. Une ancienne entrée d'objet peut alors rester si
la nouvelle description contient moins d'objets ; pour un index propre,
supprimer `data/chroma` et tout relancer.

Règles appliquées par `index_dataset` :

- **image déjà indexée** : sautée, notée dans `skipped` ;
- **réponse du VLM inutilisable** (JSON invalide, champ manquant, sujet
  principal vide) : sautée, notée dans `failed` avec la raison (tronquée à
  200 caractères), la boucle continue ;
- **toute autre erreur** (serveur injoignable, timeout, erreur
  d'embedding) : l'indexation s'arrête.

Le wrapper Ollama attend 60 s par défaut ; le premier appel au VLM peut
dépasser ce délai le temps que le modèle se charge
(`docs/essais/essai-1-timeout-vlm.md`). Les scripts et l'indexation par
l'API passent un timeout plus long. La recherche utilise un timeout de 10 s.

Depuis Python :

```python
from pathlib import Path

from v_crop_rag.service.core import index_dataset
from v_crop_rag.service.dataset_loader import list_dataset_images

images = list_dataset_images(Path("dataset"))   # .jpg, .jpeg, .png, triés
result = await index_dataset(images, vlm, embedding, index)
# {"indexed": ["beach_0.jpg", ...], "skipped": [...], "failed": [("nom.jpg", "raison"), ...]}
```

`vlm`, `embedding` et `index` sont les adaptateurs du Bloc B (`OllamaVLM`,
`OllamaEmbedding`, `ChromaVectorIndex`) ; `scripts/manual_dataset_index.py`
montre comment les construire.

## Rechercher en ligne de commande

### API

```bash
curl -X POST localhost:8000/requests/ -H "Content-Type: application/json" -d '{"query":"un ananas","k":3}'
```

`k` vaut 5 par défaut et doit être au moins 1. La documentation interactive
générée par FastAPI est sur <http://localhost:8000/docs>. Exemple réel pour
« un ananas » avec `k = 3` (`docs/essais/essai-8-api.md`, fait avant l'ajout
de `similarity` dans la réponse, distances arrondies) :

```json
[
  {"rank": 1, "image": "market_0.jpg", "distance": 0.531, "matched": "ananas jaune dans un bac"},
  {"rank": 2, "image": "kitchen_0.jpg", "distance": 0.539, "matched": "ananas vert et jaune entier, intact"},
  {"rank": 3, "image": "desktop_0.jpg", "distance": 0.859, "matched": "plante vert"}
]
```

| Champ | Sens |
|---|---|
| `rank` | 1 = la meilleure image |
| `image` | nom du fichier dans `dataset/`, servi par l'API sur `/dataset/<image>` |
| `distance` | distance ChromaDB de l'élément le mieux classé, sans le bonus de label ; plus petite = plus proche |
| `similarity` | `1 - distance / 2`, de -1 à 1 ; c'est le « Score » affiché par l'interface |
| `matched` | texte de l'élément trouvé, qui explique pourquoi l'image remonte |

Le classement retire 0,1 à la distance d'un objet dont le label est un mot
entier de la requête (`VCROP_LABEL_BONUS`, lu dans `config.py`) : une image
peut passer devant une autre dont la `distance` affichée est plus petite.
Avec `VCROP_LABEL_BONUS=0`, le classement ne dépend plus que de la distance.

### Script d'évaluation

```bash
python scripts/manual_eval_search.py
```

Il enchaîne 10 requêtes sur l'index de `data/chroma` et échoue avec
« data/chroma not found » si l'index n'existe pas.

### Python

```python
from v_crop_rag.service.search_service import search_images

results = await search_images("un vélo bleu", k=3)
```

`search_images` construit le client Ollama, l'embedder et l'index au premier
appel, puis les réutilise ; c'est la fonction qu'appelle l'API.
`search_image` (`service/core.py`) prend ces objets en paramètres :

```python
from v_crop_rag.service.core import search_image

results = await search_image("un vélo bleu", embedding, index, k=3)
```

### Erreurs

| Situation | Erreur en Python | Réponse de l'API | Message de l'interface |
|---|---|---|---|
| requête vide ou faite d'espaces | `ValueError` | 422 | « Requête invalide » |
| `k` inférieur à 1 | `ValueError` | 422 | « Requête invalide » |
| `query` n'est pas une chaîne | `TypeError` | 422 (validation FastAPI) | « Requête invalide » |
| `k` n'est pas un entier | `TypeError` (un booléen est refusé) | converti par Pydantic quand c'est possible (`true` devient 1, `"3"` devient 3), sinon 422 | - |
| serveur Ollama injoignable, ou erreur HTTP d'Ollama | `OllamaConnectionError` | 503 | « Serveur Ollama injoignable (réseau IUT requis) » |
| pas d'index (`data/chroma/chroma.sqlite3` absent) | `FileNotFoundError` | 500 | « Index de recherche absent (lancer l'indexation) » |
| API éteinte ou refusée par le navigateur (CORS) | - | - | « API injoignable (backend lancé ?) » |

## Description d'une image par le VLM

Pour chaque image, le VLM produit une description JSON conforme au schéma
[`ImageDescription`](schema-donnees.md) : `main_subject`, `background` et une
liste `detected_objects` (`label`, `color`, `position`, `state`,
`bounding_box`). `color`, `state` et `bounding_box` valent `null` quand
l'information n'est pas déterminable. En pratique, le VLM renseigne rarement
la boîte (un objet sur neuf sur `market_0.jpg`) ; elle n'entre pas dans la
recherche. Le détail de ce qui est stocké est sur la page
[Stockage vectoriel](stockage.md).

## Dépannage

Les messages affichés par l'interface sont traités dans
[Que faire si…](../utilisateur/faq.md).

| Symptôme | Solution |
|---|---|
| `make` non reconnu ou en erreur sous Windows | Utiliser les commandes PowerShell ci-dessus |
| `Activate.ps1` refusé par PowerShell | `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass`, valable pour ce terminal |
| `python` ouvre le Microsoft Store (Windows) | Utiliser `py -3.12`, ou activer le venv |
| `ensurepip is not available` (Linux) | `sudo apt install python3-venv` |
| `manual_vlm_test.py` dépasse le délai au premier appel | Relancer : le modèle n'était pas encore chargé |
| Ollama injoignable après `cp .env.example .env` | Remplacer l'adresse factice, ou supprimer la ligne `VCROP_OLLAMA_URL` |
| `permission denied` sur Docker (Linux) | `sudo usermod -aG docker $USER`, puis rouvrir la session |
| `port is already allocated` | Libérer le port 8000 ou 8080 (`docker compose down` dans l'autre copie) |
| `data/` non modifiable hors Docker (Linux) | Dossier créé par le conteneur : `sudo chown -R $USER data` |
