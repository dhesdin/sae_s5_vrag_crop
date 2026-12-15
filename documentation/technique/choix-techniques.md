# Choix techniques

Cette page regroupe les décisions techniques argumentées par bloc, extraites
du journal de bord de chacun.

## Bloc A - Perception & Retrieval

Responsable : DHESDIN Valentin.

### Schéma : composition plutôt qu'héritage

`ImageDescription`, `DetectedObject` et `BoundingBox` sont reliés par
**composition**, pas par héritage : aucune des trois classes n'est une
spécialisation d'une autre. Un `DetectedObject` n'*est pas* une
`BoundingBox`, il en *possède* optionnellement une. La relation naturelle
entre ces objets est « contient », pas « est un type de ». Un héritage aurait
pu fonctionner techniquement en Python, mais n'aurait pas reflété
correctement le domaine.

### Liste par défaut via `default_factory`

`ImageDescription.detected_objects` utilise
`Field(default_factory=list)` plutôt que `= []`. En Python, une valeur par
défaut mutable est évaluée une seule fois et partagée entre toutes les
instances qui ne fournissent pas explicitement ce champ ; `default_factory`
garantit qu'une nouvelle liste est créée à chaque instanciation.

### Contraintes de `BoundingBox`

`x`/`y` sont bornés à `>= 0`, `width`/`height` à `> 0`. Aucune borne haute
n'est posée : le schéma `BoundingBox` n'a aucun moyen de savoir si les
coordonnées dépassent l'image, puisqu'il ne connaît pas sa taille. Cette
vérification est repoussée au code métier, au moment où l'image et sa
bounding box seront disponibles ensemble (voir
[Schéma de données](schema-donnees.md)).

### Exemple JSON du prompt écrit à la main

Le gabarit JSON du prompt d'extraction (`_JSON_EXAMPLE` dans
`service/prompts.py`) est écrit à la main plutôt que généré dynamiquement à
partir du schéma Pydantic. Générer cet exemple automatiquement demanderait
une fonction récursive de sérialisation, pour un gain jugé faible au vu de la
taille actuelle du schéma. C'est un risque assumé de redondance entre
`schemas.py` et `prompts.py` : les deux peuvent diverger si l'un est modifié
sans l'autre.

Un test dédié (`tests/test_prompt.py::test_json_example_matches_schema_recursively`)
compare récursivement les clés de l'exemple du prompt à celles du schéma
(`model_fields.keys()`). Toute divergence entre les deux fait désormais
échouer les tests en CI, au lieu de rester un écart implicite entre deux
fichiers.

### Pas de `yield` dans le loader de dataset

`list_dataset_images()` (`service/dataset_loader.py`) retourne une liste
matérialisée plutôt qu'un générateur, malgré le gain mémoire potentiel d'un
`yield` sur un dataset volumineux. Le dataset du projet reste de taille
réduite, ce qui rend ce gain inutile dans ce contexte. Si le dataset devenait
un jour très volumineux, repasser à un générateur serait pertinent - au prix
de devoir boucler dessus pour accéder aux éléments, au lieu d'indexer
librement une liste.

### Parsing défensif de la réponse du VLM

Le VLM ne renvoie pas toujours du JSON propre : il peut l'entourer de texte
ou de balises Markdown. `parse_vlm_response` garde ce qui va de la première
accolade `{` à la dernière `}`, le charge, puis le valide avec Pydantic.
Tout échec (réponse vide, JSON invalide, schéma non respecté) lève une seule
exception, `VLMResponseParsingError`, qui garde la réponse brute pour le
diagnostic. Il n'y a pas de nouvelle tentative auprès du VLM : l'image est
simplement sautée.

### Un embedding par élément, pas par image

C'est le cœur du projet. Une image donne une entrée pour son décor, une par
objet détecté et une pour son sujet principal. Un détail secondaire a ainsi
son propre vecteur au lieu d'être dilué dans un vecteur global de la scène.

### Texte d'un objet : label, couleur, état

Le texte embeddé pour un objet est `label couleur état` dans cet ordre fixe
(`object_to_text`), par exemple « ananas jaune dans un bac ». La position
(« centre droit ») et la bounding box restent hors du texte : ce ne sont pas
des mots qu'un utilisateur tape dans une requête. Elles sont gardées en
métadonnées. C'est une hypothèse, elle n'a pas été mesurée.

### Bounding box aplatie

ChromaDB n'accepte que des métadonnées scalaires. La boîte est donc
découpée en `bbox_x`, `bbox_y`, `bbox_width`, `bbox_height`, avec un
booléen `has_bbox` (`bbox_to_metadata`).

### Identifiants et marqueur de fin

Les ids suivent le nom de l'image : `nom:0`, `nom:1`... pour les objets,
`nom:background` pour le décor, `nom:main` pour le sujet principal. Le
séparateur `:` évite la confusion avec les noms du dataset, qui contiennent
déjà `_numéro`.

L'entrée `main` est écrite **en dernier** : si elle est présente, l'image a
été indexée en entier. `index_dataset` lit ce marqueur avec `index.exists`
avant chaque image et saute celles qui sont déjà complètes : c'est ce qui
permet de reprendre une indexation interrompue.

### Reprise : `exists` appelé hors du `try`

Dans `index_dataset`, `exists` est appelé avant le bloc `try` qui saute les
réponses VLM inutilisables. Une `ValueError` levée par `exists` (id
invalide) n'est donc pas comptée comme une image en échec : elle arrête
l'indexation, comme les autres erreurs qui ne viennent pas du VLM.

### Tout calculer avant d'écrire

`index_image` calcule tous les embeddings d'une image avant le premier
`add`. Si un embedding échoue, rien n'est écrit pour cette image. Une panne
pendant l'écriture peut encore laisser des entrées partielles, mais
l'absence de `main` permet de la repérer : l'image est alors réindexée à la
relance. Comme `add` remplace les entrées de même id, seules d'anciennes
entrées d'objets en trop peuvent rester (si la nouvelle description a moins
d'objets) ; il faudrait une suppression par image côté stockage pour les
retirer.

### Température 0 pour le VLM

Le VLM reçoit une température de 0 par défaut (`VCROP_VLM_TEMPERATURE`) :
la même image donne la même description, ce qui rend l'index
reproductible et convient à une extraction JSON. Sur `desktop_0.jpg`, deux
appels à température 0 ont donné une sortie identique, et deux appels à
température 1 des sorties différentes (`docs/essais/essai-9-temperature.md`).
Une seule image a été testée.

### Sujet principal vide refusé

Sans sujet principal, pas d'entrée `main`, donc pas de marqueur. Le cas lève
une `ValueError` et l'image est sautée par `index_dataset`. Solution
provisoire : la validation pourrait se faire directement dans le schéma.

### Quelles erreurs sauter pendant l'indexation d'un dossier

`index_dataset` saute les images dont la réponse VLM est inutilisable
(`VLMResponseParsingError`, `ValueError`) et laisse remonter tout le reste
(réseau, timeout). Une réponse ratée ne concerne qu'une image, une panne du
serveur les concernera toutes : inutile de continuer.

### Pas de VLM à la recherche

La requête est embeddée directement par `embeddinggemma`, le même modèle que
pour l'indexation. Pas de reformulation ni de re-classement par le VLM :
une requête coûte environ 0,2 s au lieu de plusieurs dizaines de secondes.
C'est une extension possible, hors du périmètre actuel. Le seul
re-classement est le bonus de label décrit plus bas, qui ne fait appel à
aucun modèle.

### Résultats regroupés par image

L'index stocke des éléments, mais l'utilisateur cherche des images.
`search_image` renvoie donc une ligne par image `{image, distance,
matched}`, où `distance` et `matched` sont ceux de l'élément le mieux classé.
Pour avoir assez d'images différentes après regroupement, ChromaDB est
interrogé avec `k × ELEMENTS_PER_IMAGE` éléments (10 par défaut, lu dans
`config.py` depuis `VCROP_ELEMENTS_PER_IMAGE`). Le 10 vient des 11 entrées
mesurées sur `market_0.jpg` ; il reste à vérifier en comptant les doublons
sur les requêtes d'évaluation.

Avant le regroupement, les éléments sont classés par distance, avec un
bonus de 0,1 retiré à la distance d'un objet dont la métadonnée `label`
apparaît comme mot entier dans la requête, sans tenir compte de la casse
(`_ranking_score` dans `core.py`, valeur `LABEL_BONUS` lue dans `config.py`
depuis `VCROP_LABEL_BONUS`). Le classement combine
ainsi la similarité vectorielle et les métadonnées. Le bonus ne sert qu'au
classement : la `distance` renvoyée reste celle calculée par ChromaDB.

Le regroupement garde ensuite le premier élément vu pour chaque image, donc
son élément le mieux classé, sans dépendre de l'ordre renvoyé par ChromaDB.
Le regroupement lit `metadata["image"]`, présent sur toutes les entrées, au
lieu de découper l'id.

Limites connues du bonus : pas de synonymes (« moto » ne profite pas du
label « scooter »), pas de pluriels (« vélos » ne correspond pas au label
« vélo »), un label de plusieurs mots doit apparaître tel quel, et seuls les
`k × 10` éléments renvoyés par ChromaDB sont reclassés. La valeur 0,1 est
arbitraire, elle n'a pas été réglée sur les requêtes d'évaluation, et son
effet sur le score de l'évaluation n'a pas encore été mesuré.

### Requête limitée à 100 caractères

Les éléments indexés sont des textes courts. Une requête longue mélange
plusieurs idées dans un seul vecteur et ressemble moins à chacun d'eux. La
requête est donc coupée à 100 caractères (`MAX_QUERY_LENGTH`, variable
`VCROP_MAX_QUERY_LENGTH`), sans erreur.
L'interface ne limite pas la saisie : c'est le service qui coupe.

### Seuil de similarité : une requête peut n'avoir aucune réponse

La recherche des plus proches voisins renvoie toujours des résultats, même
pour « azerty qsdf » : ChromaDB donne les éléments les moins éloignés, pas
les éléments pertinents. `search_image` reçoit donc `min_similarity`
(`VCROP_MIN_SIMILARITY`, 0,6 par défaut, passé par `search_images`) : si
même l'élément le plus proche a une similarité inférieure, la recherche
renvoie une liste vide.

- **La valeur 0,6 est mesurée** (essai 16, 55 requêtes valides et 48
  absurdes) : 96 % des requêtes absurdes rejetées, 84 % des valides gardées.
  C'est le meilleur compromis (J de Youden), et c'est aussi à peu près le
  95e percentile des requêtes absurdes (0,593).
- **Le seuil porte sur la requête, pas sur chaque image** : c'est la règle
  mesurée. Quand une requête passe, ses 5 images sont affichées, même les
  moins proches.
- **La similarité brute est utilisée**, sans le bonus de label : le bonus
  change l'ordre des éléments, il ne doit pas faire passer une requête sans
  réponse.
- **`None` par défaut dans `search_image`** : le seuil est une décision de
  l'application (`search_service`), pas de la fonction de recherche. Les
  tests et le script d'évaluation gardent les scores bruts.

Limites : environ une requête valide sur six est rejetée (surtout des
détails secondaires et des décors), et des requêtes absurdes qui partagent
un mot avec l'index passent encore (« un chat noir » → « fenêtre noir »,
0,664). La valeur dépend du modèle d'embedding : à remesurer si
`VCROP_EMBEDDING_MODEL` change.

### Un point d'entrée unique pour l'API

`search_image` demande un embedder et un index déjà construits. Pour que
l'API n'ait pas à importer Ollama et ChromaDB, `search_images(query, k)`
(`service/search_service.py`) les construit à sa place :

- `_build_dependencies` est exécutée une seule fois (`functools.cache`),
  les appels suivants réutilisent le client et l'index ;
- elle vérifie d'abord que `data/chroma/chroma.sqlite3` existe, sinon elle
  lève `FileNotFoundError`, avant d'ouvrir une connexion à Ollama. Tester le
  fichier plutôt que le dossier évite qu'un dossier vide passe pour un
  index ; cela prouve qu'un index existe, pas qu'il est complet ;
- le client Ollama utilise un timeout de 10 s, suffisant pour un embedding ;
- `search_images` n'attrape aucune exception : c'est l'API qui connaît ses
  codes HTTP. `_build_dependencies` est séparée pour que les tests la
  remplacent par de faux objets.

## Bloc B - Infra & données

Responsable : GOBFERT Frédéric. Choix constatés dans le code et dans
`docs/FRED_REPORT.md`.

### Interfaces abstraites devant Ollama et ChromaDB

`BaseVLM`, `BaseEmbedding` et `BaseVectorIndex` isolent le reste du code des
outils concrets. `ChromaVectorIndex` hérite de `BaseVectorIndex` pour pouvoir
changer de base vectorielle sans toucher au Bloc A. Les tests du Bloc A en
profitent : ils remplacent ces classes par des faux.

### Adaptateurs asynchrones

Les adaptateurs et le wrapper sont passés en asynchrone (httpx) en octobre.
Le Bloc A a suivi : `index_image`, `index_dataset` et `search_image` sont des
fonctions `async`.

### `add` en upsert, et `exists`

`ChromaVectorIndex.add` appelle `upsert` et non `add` de ChromaDB : d'après
le commentaire du code, `add` ignore sans erreur un id déjà présent. Une
relance de l'indexation sur des ids existants avait d'ailleurs donné des
distances identiques, comme si rien n'avait été remplacé. `exists(id)` interroge la collection sans charger les
vecteurs (`include=[]`) ; c'est elle qui permet la reprise.

### Score `similarity`

Chaque résultat porte, en plus de la distance, une similarité cosinus
calculée par `1 - distance / 2`. La formule vient de la métrique par défaut
de ChromaDB (L2 au carré) et de vecteurs de norme 1 : L2² = 2 - 2 × cos.
L'interface affiche ce score, plus lisible qu'une distance.

### Température du VLM validée

`OllamaVLM` refuse une température qui n'est pas un nombre (un booléen est
refusé) ou qui sort de l'intervalle [0, 1], puis l'envoie à Ollama dans
`options.temperature` à chaque génération.

### Validation des entrées dans les adaptateurs

Chaque adaptateur vérifie d'abord le type, puis la valeur (chaîne vide,
vecteur vide, `k <= 0`) avant d'appeler Ollama ou ChromaDB. Le Bloc A a
repris la même convention en deux temps dans ses propres fonctions.

### Configuration par variables d'environnement

L'URL du serveur, les noms des modèles (PR #18), la température du VLM
(PR #33), les délais d'attente (PR #43), le mode thinking (PR #44), les
hyperparamètres de la recherche (`VCROP_ELEMENTS_PER_IMAGE`,
`VCROP_MAX_QUERY_LENGTH`, `VCROP_LABEL_BONUS`, PR #45, puis
`VCROP_MIN_SIMILARITY`) et la limite de
génération du VLM (`VCROP_VLM_NUM_PREDICT`) sont lus depuis `.env` ou
l'environnement (`VCROP_*`), avec des valeurs par défaut pour la CI. Aucun
de ces réglages n'est écrit en dur dans le code qui l'utilise. Une variable
déjà définie dans l'environnement n'est pas écrasée par `.env`.

Une valeur invalide arrête l'application au démarrage avec le nom de la
variable : l'erreur est vue tout de suite, pas au premier appel à Ollama ou
à la première recherche. Sont refusés un délai qui n'est pas un nombre > 0,
un `VCROP_VLM_THINK` autre que `true` / `false`, un nombre d'éléments, de
caractères ou de tokens qui n'est pas un entier ≥ 1, un bonus négatif, et
un seuil de similarité hors de [-1, 1] (par exemple `60` au lieu de `0.6`). `nan` est
refusé partout : toute comparaison avec `nan` est fausse, donc un test
`value <= 0` le laisserait passer ; le code teste `not value > 0`.

### Paramètres des modèles

Mesurés le 15/12/2026 sur le serveur de l'IUT (Ollama 0.33.3), avec
`POST /api/show` et `GET /api/ps` (détail : `docs/essais/essai-13-parametres-ollama.md`).

| | `qwen3-vl:8b-instruct` (VLM) | `embeddinggemma:latest` (embedding) |
| --- | --- | --- |
| Paramètres, quantification | 8,2 milliards, Q4_K_M | 308 millions, BF16 |
| Capacités (`capabilities`) | `completion`, `vision`, `tools` (pas `thinking`) | `embedding` |
| Fenêtre maximale du modèle (`context_length`) | 262 144 tokens | 2 048 tokens |
| Fenêtre réellement chargée par le serveur (`/api/ps`) | **4 096 tokens** (valeur par défaut du serveur, `num_ctx` non fixé) | 2 048 tokens (`num_ctx` du modèle) |
| Dimension de sortie | - | **768** (vecteurs de norme 1) |
| Température | 0 envoyée (`VCROP_VLM_TEMPERATURE`), 1 par défaut dans le modèle | - |

Un appel d'indexation consomme **1 600 tokens de prompt** (image + consignes,
`prompt_eval_count`, identique pour une image portrait ou paysage de
1000 × 667 pixels). Il reste donc environ 2 500 tokens pour la réponse avant
d'atteindre 4 096. La plus longue réponse réussie mesurée fait 716 tokens
(essai 12).

### Mode thinking

L'API d'Ollama accepte `think: true / false` dans `/api/generate`. Un modèle
« thinking » écrit alors son raisonnement dans le champ `thinking`, séparé
de `response`. Le wrapper envoie `think` seulement s'il est fourni (`None` =
non envoyé, défaut du modèle) et garde `thinking` dans `OllamaGenerateResult`.
L'application envoie `think: false` (`VCROP_VLM_THINK`) : pour une extraction
JSON, un raisonnement n'apporte rien et ralentit la génération.

`qwen3-vl:8b-instruct` est une version *instruct*, sans thinking : avec
`think: true`, Ollama répond **HTTP 400** `"qwen3-vl:8b-instruct" does not
support thinking`. L'erreur remonte comme `OllamaHTTPError`, donc chaque
image est sautée avec ce message (raison visible dans `failed`). Pour activer
le thinking, il faut changer de modèle (une version thinking de qwen3-vl)
avec `VCROP_VLM_MODEL`.

### Dépassement de contexte

- **Réponse coupée** : quand la fenêtre (ou `num_predict`) est pleine, Ollama
  arrête la génération sans erreur HTTP, avec `done_reason: "length"`. Le JSON
  est alors coupé. `OllamaVLM` le détecte et lève
  `OllamaTruncatedResponseError` (« answer cut after N generated tokens »),
  plus clair que l'erreur de parsing qu'il provoquerait. L'indexation saute
  l'image. C'est l'explication la plus probable de l'échec de `beach_1.jpg` à
  l'essai 10 : une boucle de répétition de plus de 2 500 tokens, JSON coupé.
- **Limite de génération (`num_predict`)** : `OllamaVLM` envoie
  `num_predict: 1500` dans les `options` (`VCROP_VLM_NUM_PREDICT`). Ollama
  s'arrête alors au 1 500e token généré, avec le même `done_reason: "length"`,
  et l'image est sautée (« answer cut after 1500 generated tokens ...
  num_predict (1500) or context window reached »). Raisons :
    - une boucle de répétition est coupée vers 1 min 30 (24 s fixes + 1 500
      tokens à 22,5 tokens/s) au lieu de remplir la fenêtre, environ 2 min 15 ;
    - la limite ne dépend plus du serveur : la fenêtre de 4 096 tokens est la
      valeur par défaut d'Ollama 0.33.3. Si le serveur chargeait la fenêtre
      complète du modèle (262 144 tokens), une boucle tournerait jusqu'au
      délai d'attente (300 s) ;
    - 1 500 laisse une marge de deux fois la plus longue réponse correcte
      mesurée (716 tokens, essai 12).

    Vérifié sur le serveur de l'IUT avec `bench_2.jpg` : `num_predict: 50`
    coupe la réponse à 50 tokens et l'image est mise en échec ; avec 1 500,
    la réponse normale (178 tokens) est inchangée. Si des images correctes
    sont coupées sur un run complet, augmenter `VCROP_VLM_NUM_PREDICT`.
- **Mémoire insuffisante (OOM)** : Ollama répond HTTP 500 avec un message
  (`model requires more system memory...`). L'erreur remonte comme
  `OllamaHTTPError` : image sautée à l'indexation, 502 avec le message
  d'Ollama à la recherche (essai 11).
- **Embedding** : une requête est limitée à 100 caractères
  (`MAX_QUERY_LENGTH`) et un texte d'élément fait quelques dizaines de mots,
  très loin des 2 048 tokens d'`embeddinggemma`.

### Pas de streaming

Les appels utilisent `stream: false` : Ollama renvoie la réponse en une seule
fois. Avec le streaming, les tokens arriveraient au fil de l'eau, mais :

- la réponse du VLM est un JSON à parser en entier : un morceau partiel est
  inutilisable ;
- l'indexation tourne en tâche de fond, et l'interface suit déjà la
  progression image par image (barre, durée et tokens/s de la dernière image) ;
- une recherche ne fait qu'un embedding (environ 0,2 s), qui ne génère aucun
  token.

Les temps longs sont gérés par les délais d'attente (`VCROP_*_TIMEOUT_S`,
`OllamaTimeoutError`) plutôt que par le streaming.

## Bloc C - Interface & livraison

Responsable : LEVITRE Mathys. Choix constatés dans le code sur main
(`backend/`, `frontend/`, `docker/`).

### Interface en conversation

L'interface (Vue 3, Vite, Pinia pour l'état) est pensée comme une
messagerie : l'utilisateur tape sa recherche et les résultats arrivent comme
une réponse dans le fil. Elle demande toujours 5 images (`k: 5`) et bloque
une nouvelle recherche tant que la précédente n'a pas répondu.

### Score affiché tel quel

Pour chaque image, l'interface affiche le score `similarity` brut arrondi à
deux décimales (par exemple 0,73), sans le convertir en pourcentage : aucun
seuil fiable de pertinence n'a été mesuré.

### API FastAPI

L'API est écrite avec FastAPI, organisée en routeurs (`RequestsRouter`,
`ResponsesRouter`). La recherche passe par `POST /requests/` avec un modèle
`Request` (`query`, `k` à 5 par défaut, au moins 1) et renvoie des
`SearchResult` (`rank`, `image`, `distance`, `similarity`, `matched`). Les
erreurs du moteur deviennent des codes HTTP (422, 503, 500), que
l'interface traduit en messages lisibles.

L'API sert aussi les images du dataset sur `/dataset/<image>`, pour les
vignettes, et autorise les origines du serveur de développement Vite (5173)
et de l'interface Docker (8080) par CORS.

### Conteneurisation

Le Dockerfile du frontend construit l'interface avec Node puis la sert en
statique sur le port 8080. Celui du backend installe le projet en mode
éditable dans `/app`, pour que `config.py` retrouve `data/chroma` et
`dataset/` à partir de l'emplacement des sources. L'index `data/` n'est pas
copié dans l'image : il est monté depuis la machine hôte. ChromaDB est
embarqué dans le backend, il n'y a pas de service ChromaDB séparé.

<!-- TODO (Mathys) : relire et compléter. -->
