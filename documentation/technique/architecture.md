# Architecture

## Vue d'ensemble

Le projet fonctionne en deux temps :

- **l'indexation**, lente, une fois par image : le VLM décrit la photo, chaque
  élément de la description est transformé en vecteur et rangé dans ChromaDB ;
- **la recherche**, rapide, à chaque requête : le texte de l'utilisateur est
  transformé en vecteur par le même modèle d'embedding et comparé à l'index.
  Le VLM n'intervient pas à ce moment-là.

L'utilisateur passe par l'interface web, qui appelle l'API, qui appelle le
moteur.

```mermaid
flowchart LR
    subgraph IDX["Indexation (1 fois par image, ~50 s)"]
        I[dataset/*.jpg] --> V[VLM qwen3-vl<br/>description JSON]
        V --> P[parsing<br/>ImageDescription]
        P --> E1[embeddinggemma<br/>1 vecteur par élément]
    end
    E1 --> DB[(ChromaDB<br/>data/chroma)]
    subgraph RCH["Recherche (chaque requête, ~0,2 s)"]
        Q[requête texte] --> E2[embeddinggemma]
        E2 --> S[search_image<br/>bonus de label<br/>regroupement par image]
    end
    DB --> S
    S --> R[liste d'images classées]
```

## Découpage en blocs

Chaque membre possède un périmètre de code. La répartition complète est dans
`docs/COMMON_REPORT.md`.

| Bloc | Responsable | Périmètre |
|---|---|---|
| A - Perception & Retrieval | DHESDIN Valentin | `service/`, schéma, prompt, parsing, indexation, recherche, `dataset/`, CI |
| B - Infra & données | GOBFERT Frédéric | `ollama_client/`, `storage/` |
| C - Interface & livraison | LEVITRE Mathys | `frontend/`, `backend/` (API), `docker/`, `docker-compose.yml` |

La règle entre blocs :

- le **Bloc C** n'appelle qu'une fonction de service du Bloc A,
  `search_images(query, k)` (`service/search_service.py`), sans importer
  Ollama ni ChromaDB ;
- le **Bloc A** n'utilise le Bloc B qu'à travers ses interfaces abstraites
  (`BaseVLM`, `BaseEmbedding`, `BaseVectorIndex`), jamais Ollama ou ChromaDB
  en direct.

Grâce à ces interfaces, tous les tests du Bloc A tournent avec de faux
modèles et un faux index, sans réseau.

```mermaid
flowchart TB
    F["Bloc C<br/>frontend Vue"] -->|POST /requests/| C["Bloc C<br/>API FastAPI"]
    C -->|search_images| A["Bloc A<br/>service/"]
    A -->|BaseVLM / BaseEmbedding| B1["Bloc B<br/>ollama_client/"]
    A -->|BaseVectorIndex| B2["Bloc B<br/>storage/"]
    B1 --> O[(Serveur Ollama IUT)]
    B2 --> DB[(ChromaDB)]
```

## Bloc A - Perception & Retrieval

Responsable : DHESDIN Valentin.

Le Bloc A transforme une image en entrées d'index, puis retrouve des images à
partir d'un texte.

| Composant | Fichier | État sur main |
|---|---|---|
| Schéma d'extraction (`ImageDescription`, `DetectedObject`, `BoundingBox`) | `service/schemas.py` | Fait, testé |
| Prompt d'extraction VLM | `service/prompts.py` | Fait, cohérence avec le schéma vérifiée par un test |
| Parsing défensif de la réponse VLM | `service/parsing.py` | Fait, 11 tests |
| Listing du dataset | `service/dataset_loader.py` | Fait, testé |
| Conversion en texte et métadonnées (`object_to_text`, `bbox_to_metadata`, `image_to_metadata`) | `service/utils.py` | Fait, testé |
| Indexation d'une image (`index_image`) | `service/core.py` | Fait, 12 tests, essai réel le 10/11 |
| Indexation d'un dossier (`index_dataset`), avec reprise | `service/core.py` | Fait, 4 tests, 30 images indexées sur le serveur IUT, reprise vérifiée (essai 7) |
| Recherche (`search_image`), avec bonus de label | `service/core.py` | Fait, 11 tests, évaluée sur 10 requêtes (avant le bonus) |
| Point d'entrée de la recherche pour l'API (`search_images`) | `service/search_service.py` | Fait, 5 tests |

Les trois fonctions de `core.py` et `search_images` sont asynchrones, comme
les adaptateurs du Bloc B, mais les appels sont faits l'un après l'autre
(pas de parallélisme).

Les choix de conception sont expliqués dans
[Choix techniques](choix-techniques.md), les mesures dans
[Essais et mesures](essais.md).

## Bloc B - Infra & données

Responsable : GOBFERT Frédéric.

Le Bloc B fournit l'accès aux modèles et au stockage, derrière des
interfaces que le Bloc A consomme.

**Accès aux modèles** (`src/v_crop_rag/ollama_client/`) :

- `base.py` : interfaces `BaseVLM.generate(prompt, image) -> str` et
  `BaseEmbedding.embed(text) -> list[float]`, toutes deux asynchrones.
  `BaseVLM.generate_with_metrics` renvoie en plus un `GenerationMetrics`
  (durée, tokens générés, tokens/s) ; par défaut sans mesure, `OllamaVLM`
  la redéfinit avec les chiffres d'Ollama ;
- `vlm.py`, `embedding.py` : adaptateurs `OllamaVLM` et `OllamaEmbedding`,
  qui valident leurs entrées puis délèguent au wrapper. `OllamaVLM` envoie
  aussi la température (entre 0 et 1, 0 par défaut), le schéma JSON attendu
  (`format`), le mode thinking (`think`) et le nombre maximal de tokens
  générés (`num_predict`), et lève
  `OllamaTruncatedResponseError` si la réponse a été coupée
  (`done_reason: "length"`) ;
- `ollama_wrapper_iut.py` : client HTTP asynchrone (httpx) fourni par l'IUT,
  qui parle à l'API d'Ollama (`/api/generate`, `/api/embed`, `/api/tags`,
  `/api/version`). Il convertit les erreurs de httpx en exceptions
  distinctes : `OllamaConnectionError` (injoignable), `OllamaTimeoutError`
  (délai dépassé), `OllamaHTTPError` (erreur HTTP, avec le code et le
  message d'Ollama), `OllamaModelNotFoundError` (404),
  `OllamaResponseError` (réponse illisible). Timeout par défaut : 60 s,
  remplacé par les valeurs de la configuration.

**Configuration** (`src/v_crop_rag/config.py`) : URL, modèles, température,
thinking, délais et hyperparamètres de la recherche, lus depuis `.env`
(`VCROP_*`) et vérifiés au démarrage. Liste dans
[Utilisation pour les développeurs](utilisation-developpeur.md#configuration).

**Indexation en tâche de fond** (`src/v_crop_rag/service/indexing_service.py`,
avec les Blocs A et C) : un seul run à la fois pour tout le backend, et un
état (`IndexingState`) que l'API renvoie sur `GET /indexing/` : compteurs,
images en échec, métriques par image.

**Stockage** (`src/v_crop_rag/storage/`) :

- `base.py` : interface `BaseVectorIndex` avec `add(id, vector, metadata)`
  (remplace une entrée de même id), `query(vector, k) -> list[VectoreSearchResult]`
  et `exists(id) -> bool` ;
- `chroma.py` : `ChromaVectorIndex`, implémentation persistante sur disque
  avec ChromaDB.

Le passage en asynchrone des adaptateurs et du wrapper a été fusionné sur
main le 11/10/2026 (PR #16), `exists` et l'upsert le 26/11/2026 (PR #23), le
score `similarity` le 26/11/2026 (PR #27), la température du VLM et
l'indexation depuis l'interface le 08/12/2026 (PR #33 et #36), la sortie
structurée sur le bouton le 10/12/2026 (PR #40), les exceptions distinctes
le 14/12/2026 (PR #41), puis le 15/12/2026 les métriques d'inférence
(PR #42), les délais configurables (PR #43), le mode thinking et la
détection d'une réponse coupée (PR #44) et les hyperparamètres dans `.env`
(PR #45). Le détail du stockage est sur la page
[Stockage vectoriel](stockage.md).

Choix de conception :

- **Des interfaces abstraites** (`BaseVLM`, `BaseEmbedding`,
  `BaseVectorIndex`) : le Bloc A n'importe ni Ollama ni ChromaDB. Ses tests
  tournent avec de faux modèles et un faux index, sans réseau, donc aussi
  dans la CI.
- **De l'asynchrone partout** : un appel au VLM dure de 30 s à plusieurs
  minutes (essais 10 et 12). Avec des appels asynchrones, l'API continue de répondre pendant
  une indexation : une recherche lancée en plein run a répondu normalement
  (essai 10).
- **Des exceptions distinctes plutôt qu'une seule** : chaque couche décide
  avec le type d'erreur. L'indexation saute l'image ou s'arrête, l'API
  choisit le code HTTP (502, 503, 504), le front affiche un message qui
  nomme la cause (essai 11).
- **Des mesures facultatives** : `generate_with_metrics` a une version par
  défaut dans `BaseVLM`. Un VLM qui ne sait pas mesurer reste valable, et les
  faux VLM des tests n'ont pas eu à changer.

## Bloc C - Interface & livraison

Responsable : LEVITRE Mathys.

Le Bloc C porte l'interface web, l'API qui la relie au moteur, et la
conteneurisation. Tout est sur main depuis le 08/12/2026 (PR #30 et #31).

| Élément | Où | Contenu |
|---|---|---|
| API | `backend/` | FastAPI. `POST /requests/` reçoit `{query, k}` et renvoie une liste de `{rank, image, distance, similarity, matched}`. `GET /` et `GET /health` répondent un message fixe. `/dataset/<image>` sert les images du dataset. `/responses` est une route de démonstration qui renvoie des réponses fixes |
| Interface web | `frontend/` | Vue 3 + Vite + Pinia : page d'accueil, zone de saisie, fil de conversation où chaque réponse affiche les images trouvées (rang, vignette, score, texte trouvé), alertes, centre d'aide |
| Docker | `docker/`, `docker-compose.yml` | Deux services : `backend` (Python 3.12, port 8000) et `frontend` (build Vite servi par `http-server`, port 8080) |

L'API traduit les erreurs du moteur en codes HTTP : `ValueError` en 422,
Ollama injoignable en 503, délai dépassé en 504, autre erreur d'Ollama
(modèle introuvable, erreur HTTP, réponse illisible) en 502, pas d'index en
500. Le tableau complet est dans
[Utilisation pour les développeurs](utilisation-developpeur.md#erreurs).
`POST /indexing/` lance l'indexation en tâche de fond (202, 409 si déjà en
cours) et `GET /indexing/` renvoie sa progression et ses métriques.
Le détail du lancement est sur la page
[Déploiement applicatif](deploiement.md).

<!-- TODO (Mathys) : relire et compléter (organisation des composants Vue,
     raisons des choix). -->
