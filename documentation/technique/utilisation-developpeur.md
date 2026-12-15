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
| `VCROP_VLM_NUM_PREDICT` | Nombre maximal de tokens générés par le VLM pour une image (entier ≥ 1) ; au-delà, l'image est mise en échec | `1500` |
| `VCROP_SEARCH_TIMEOUT_S` | Délai d'attente d'Ollama pour une recherche (secondes, > 0) | `10` |
| `VCROP_INDEXING_TIMEOUT_S` | Délai d'attente d'Ollama pour décrire une image (secondes, > 0) | `300` |
| `VCROP_ELEMENTS_PER_IMAGE` | Éléments demandés à Chroma par image voulue, `k ×` cette valeur (entier ≥ 1) | `10` |
| `VCROP_MAX_QUERY_LENGTH` | Caractères de la requête gardés avant l'embedding (entier ≥ 1) | `100` |
| `VCROP_LABEL_BONUS` | Distance retirée à un objet dont le label est un mot de la requête (nombre ≥ 0 ; 0 = classement vectoriel seul) | `0.1` |
| `VCROP_MIN_SIMILARITY` | Similarité minimale de l'élément le plus proche pour qu'une recherche renvoie des images (de -1 à 1 ; -1 = pas de seuil) | `0.6` |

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
depuis le bouton (essai 10), 44,3 s par image sur 4 images avec la sortie
structurée (essai 12). Voir [Essais et mesures](essais.md).

Une image est considérée comme indexée quand son entrée `nom:main` existe.
Cette entrée est écrite en dernier : une image coupée au milieu de
l'écriture est réindexée. Une ancienne entrée d'objet peut alors rester si
la nouvelle description contient moins d'objets ; pour un index propre,
supprimer `data/chroma` et tout relancer.

Règles appliquées par `index_dataset` (`service/core.py`) :

| Situation | Erreur en Python | Effet |
|---|---|---|
| image déjà indexée (son entrée `nom:main` existe) | - | sautée, comptée dans `skipped` |
| réponse du VLM inutilisable (JSON invalide, champ manquant, sujet principal vide) | `VLMResponseParsingError`, `ValueError` | image en échec, la boucle continue |
| réponse coupée (`done_reason: "length"` : `VCROP_VLM_NUM_PREDICT` ou fenêtre de contexte atteint) | `OllamaTruncatedResponseError` | image en échec, la boucle continue |
| Ollama ne répond pas dans `VCROP_INDEXING_TIMEOUT_S` | `OllamaTimeoutError` | image en échec, la boucle continue |
| Ollama répond une erreur HTTP pour cette image (500 mémoire insuffisante, 400 thinking refusé...) | `OllamaHTTPError` | image en échec, la boucle continue |
| modèle absent du serveur (HTTP 404) | `OllamaModelNotFoundError` | **arrêt** : « Modèle introuvable sur le serveur Ollama : ... » |
| serveur Ollama injoignable | `OllamaConnectionError` | **arrêt** : « Serveur Ollama injoignable » |
| toute autre erreur (réponse d'Ollama illisible `OllamaResponseError`, erreur de ChromaDB...) | - | **arrêt** : « Erreur inattendue : ... » |

Une image en échec est notée dans `failed` avec la raison, tronquée à 200
caractères. La règle : une erreur qui peut ne toucher que cette image la
fait sauter ; une erreur qui ferait échouer toutes les images suivantes
(modèle absent, serveur éteint) arrête l'indexation au lieu d'accumuler des
échecs (essai 11). Une relance ne retraite que les images absentes de
l'index, donc aussi celles en échec.

Le wrapper Ollama attend 60 s par défaut, trop peu pour le premier appel au
VLM, le temps que le modèle se charge (`docs/essais/essai-1-timeout-vlm.md`).
L'application lui passe donc `VCROP_INDEXING_TIMEOUT_S` (300 s) pour
l'indexation et `VCROP_SEARCH_TIMEOUT_S` (10 s) pour la recherche, voir
[Configuration](#configuration).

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

### Par l'API

```bash
curl -X POST localhost:8000/indexing/   # lance l'indexation, répond tout de suite
curl localhost:8000/indexing/           # progression, à interroger régulièrement
```

`POST /indexing/` lance l'indexation en tâche de fond et répond sans
attendre la fin :

| Code | Cas |
|---|---|
| 202 | indexation lancée ; le corps est l'état juste après le lancement (`running`, avec `total`) |
| 409 | une indexation est déjà en cours (« Indexation déjà en cours ») |
| 500 | dossier `dataset/` absent (« Dossier dataset absent ») |

`GET /indexing/` répond toujours 200 avec l'état courant. L'interface
l'interroge toutes les 2 s pendant un run. Exemple en fin de run (valeurs
de l'essai 12, liste `metrics` raccourcie) :

```json
{
  "status": "done",
  "done": 30,
  "total": 30,
  "indexed": 4,
  "skipped": 26,
  "failed": [],
  "metrics": [
    {"image": "bench_2.jpg", "duration_s": 32.5, "generated_tokens": 176, "tokens_per_second": 22.8},
    {"image": "beach_1.jpg", "duration_s": 57.2, "generated_tokens": 716, "tokens_per_second": 22.1}
  ],
  "error": null
}
```

| Champ | Sens |
|---|---|
| `status` | `idle` (rien lancé depuis le démarrage du backend), `running`, `done` ou `error` |
| `done` / `total` | images traitées (indexées + déjà présentes + en échec) / images du dataset |
| `indexed`, `skipped` | images indexées pendant ce run, images déjà présentes |
| `failed` | `[{"image", "reason"}]`, images en échec avec la raison |
| `metrics` | une entrée par image indexée pendant ce run (voir ci-dessous) |
| `error` | raison de l'arrêt quand `status` vaut `error`, sinon `null` |

Mesures de `metrics`, renvoyées par Ollama avec chaque réponse du VLM
(`null` si Ollama ne les envoie pas) :

| Champ | Source Ollama | Sens |
|---|---|---|
| `duration_s` | `total_duration` | temps d'inférence mesuré par le serveur, chargement du modèle et lecture de l'image compris |
| `generated_tokens` | `eval_count` | tokens de la réponse |
| `tokens_per_second` | `eval_count / eval_duration` | vitesse de génération |

Une image en échec n'a pas de mesures : elles ne sont gardées que pour une
image indexée, même quand le VLM a répondu (réponse coupée ou JSON
invalide). L'interface affiche les mesures de
la dernière image sous la barre de progression, et leur moyenne dans
l'alerte de fin. L'état est gardé en mémoire : un redémarrage du backend le
remet à `idle`, mais l'index, lui, est sur disque.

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

La réponse porte aussi l'en-tête `Server-Timing`, par exemple
`search;dur=116.0` : la durée de la recherche dans l'API, en millisecondes
(embedding de la requête et requête ChromaDB). `curl -i` l'affiche, ainsi
que l'onglet Réseau des outils du navigateur. L'interface le lit pour
afficher « Recherche en 0.12 s » sous chaque réponse. Le backend le
déclare dans `expose_headers` (CORS) : sans cela, le navigateur le
cacherait au front, servi depuis un autre port. Mesures de l'essai 12 :
1,84 s pour la première recherche après le démarrage, 0,12 s ensuite.

Le classement retire 0,1 à la distance d'un objet dont le label est un mot
entier de la requête (`VCROP_LABEL_BONUS`, lu dans `config.py`) : une image
peut passer devant une autre dont la `distance` affichée est plus petite.
Avec `VCROP_LABEL_BONUS=0`, le classement ne dépend plus que de la distance.

Une recherche peut renvoyer une **liste vide** (`[]`, code 200) : quand même
l'élément le plus proche de l'index a une similarité inférieure à
`VCROP_MIN_SIMILARITY` (0,6), la requête est considérée comme sans réponse
(« azerty qsdf », « une girafe »). Sans ce seuil, la recherche des plus
proches voisins renverrait toujours 5 images. Le seuil porte sur la requête
entière : quand elle passe, les images moins proches restent affichées.
L'interface affiche alors « Aucune image trouvée ». Mesure et choix de la
valeur : `docs/essais/essai-16-seuil-similarite.md`. Les scripts
`manual_eval_search.py` et `manual_similarity_threshold.py` mesurent sans ce
seuil : le premier appelle `search_image` sans `min_similarity`, le second
demande un backend lancé avec `VCROP_MIN_SIMILARITY=-1`.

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
| serveur Ollama injoignable | `OllamaConnectionError` | 503 | « Serveur Ollama injoignable (réseau IUT requis) » |
| Ollama ne répond pas dans `VCROP_SEARCH_TIMEOUT_S` | `OllamaTimeoutError` | 504 | « Le serveur Ollama met trop de temps à répondre, réessayer » |
| modèle d'embedding absent du serveur (HTTP 404) | `OllamaModelNotFoundError` | 502 | « Modèle introuvable sur le serveur Ollama : » suivi du message d'Ollama |
| autre erreur HTTP d'Ollama (500 mémoire insuffisante...) | `OllamaHTTPError` | 502 | « Erreur du serveur Ollama (HTTP 500) : » suivi du message d'Ollama |
| réponse d'Ollama illisible (pas du JSON, champ manquant) | `OllamaResponseError` | 502 | « Réponse invalide du serveur Ollama » |
| pas d'index (`data/chroma/chroma.sqlite3` absent) | `FileNotFoundError` | 500 | « Index de recherche absent (lancer l'indexation) » |
| API éteinte ou refusée par le navigateur (CORS) | - | - | « API injoignable (backend lancé ?) » |

Les codes suivent leur sens HTTP, l'API servant d'intermédiaire vers
Ollama : 503 quand Ollama n'est pas joignable, 504 quand il ne répond pas à
temps, 502 quand il répond mal. Pour 503, 504, 500 et 422, l'interface
affiche son propre texte (`ERRORS_BY_STATUS`, `frontend/src/scripts/messages.ts`).
Pour 502, elle affiche le `detail` du backend, qui reprend le message
d'Ollama : l'utilisateur lit la vraie cause (démonstration avec un faux
serveur Ollama : `docs/essais/essai-11-erreurs-ollama.md`).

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
