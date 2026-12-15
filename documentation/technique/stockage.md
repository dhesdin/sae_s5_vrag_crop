# Stockage vectoriel

Les vecteurs sont stockés dans **ChromaDB**, en mode persistant sur disque.
Le code d'accès appartient au Bloc B (`src/v_crop_rag/storage/`) ; le contenu
des entrées est décidé par le Bloc A, qui les écrit.

## Interface

Le Bloc A ne voit ChromaDB qu'à travers `BaseVectorIndex`
(`storage/base.py`) :

```python
class BaseVectorIndex(ABC):
    def add(self, id: str, vector: list[float], metadata: dict) -> None: ...
    def query(self, vector: list[float], k: int = 5) -> list[VectoreSearchResult]: ...
    def exists(self, id: str) -> bool: ...
```

- `add` remplace l'entrée si l'id existe déjà (upsert) ;
- `exists` dit si un id est déjà stocké, sans charger le vecteur ;
- `VectoreSearchResult` contient `id`, `distance`, `similarity` et
  `metadata`.

L'implémentation `ChromaVectorIndex` (`storage/chroma.py`) ouvre un
`PersistentClient` sur un dossier et crée la collection si elle n'existe
pas :

```python
index = ChromaVectorIndex(path="data/chroma", collection_name="crop_embeddings")
```

Elle vérifie les entrées avant chaque appel (id non vide, vecteur non vide de
nombres, `k` entier positif). Elle est couverte par 53 tests
(`tests/test_chroma.py`), dont des tests d'intégration avec un vrai ChromaDB
qui vérifient la persistance.

## Où sont les données

- Dossier : `data/chroma`, ignoré par git (`data/` est dans `.gitignore`).
- Collection : `crop_embeddings`.

L'index n'est donc pas versionné : il faut le reconstruire avec
`scripts/manual_dataset_index.py` (environ 26 minutes, voir
[Utilisation pour les développeurs](utilisation-developpeur.md#indexer-en-ligne-de-commande)). Avec Docker
Compose, le dossier `data/` de la machine est monté dans le conteneur du
backend (`/app/data`) : l'API lit le même index.

## Ce que contient une entrée

Une image indexée produit une entrée pour son décor, une par objet détecté et
une pour son sujet principal. Exemple pour `market_0.jpg` (textes tirés des
essais, ils changent un peu à chaque passage du VLM) :

| id | `type` | `text` (ce qui a été embeddé) |
|---|---|---|
| `market_0:background` | `background` | « marché aux fruits et légumes intérieur, ... » |
| `market_0:0`, `market_0:1`, ... | `object` | « ananas jaune dans un bac », ... |
| `market_0:main` | `main_subject` | « un vendeur de fruits en train de manipuler un téléphone portable » |

Métadonnées présentes sur **toutes** les entrées : `image` (nom du fichier),
`type` et `text`. La recherche s'appuie sur `image` pour regrouper les
résultats et sur `text` pour expliquer un résultat.

Métadonnées en plus pour les objets : `label`, `position`, `has_bbox`, et
quand la boîte existe `bbox_x`, `bbox_y`, `bbox_width`, `bbox_height`.

Les vecteurs viennent d'`embeddinggemma` : 768 dimensions, norme 1 (mesuré :
0,9999999 sur l'essai du 10/11/2026).

## Distance

La collection est créée sans préciser de métrique, donc avec celle par
défaut de ChromaDB, la distance euclidienne au carré (L2²). Comme les
vecteurs sont de norme 1, elle classe les résultats exactement comme le
cosinus : L2² = 2 - 2 × cos. Une distance de 0,46 correspond donc à un
cosinus d'environ 0,77, et 0 à deux textes identiques.

`ChromaVectorIndex` fait ce calcul pour chaque résultat et le renvoie dans
`similarity` (`1 - distance / 2`). La formule n'est juste que si la
métrique reste L2² et les vecteurs de norme 1.

## Limites connues

- **Pas de suppression par image** : réindexer une image remplace les
  entrées de même id, mais une ancienne entrée d'objet en trop peut rester
  si la nouvelle description a moins d'objets.
- **Métrique cosinus non configurée** : la collection est toujours créée
  sans réglage. Sans conséquence sur le classement tant que les vecteurs
  sont normalisés, mais ce n'est pas explicite dans le code, et le calcul de
  `similarity` en dépend.

Ces deux points sont des pistes de travail pour le Bloc B.

## Choix de conception

- **ChromaDB en mode persistant** (`PersistentClient`) : pas de serveur à
  lancer, l'index est un dossier. Il se monte tel quel dans le conteneur
  Docker et se supprime pour repartir de zéro.
- **Une interface réduite à trois méthodes** (`add`, `query`, `exists`) :
  c'est tout ce dont le Bloc A a besoin. Il ne dépend pas de ChromaDB, et
  ses tests utilisent un faux index en mémoire.
- **`upsert` plutôt que `add`** : vérifié avec ChromaDB 1.5.9, un second
  `add` sur un id existant est ignoré sans erreur, et l'ancienne entrée
  reste. Avec `upsert`, réindexer une image remplace bien ses entrées.
- **`exists` sans charger le vecteur** (`get(ids=[id], include=[])`) :
  appelé pour chaque image au début de l'indexation (entrée `nom:main`),
  il doit rester rapide. Relancer l'indexation sur les 30 images déjà
  indexées prend 0,14 s (essai 7).
- **Vérification stricte des nombres** (`type(x) in (int, float)` et non
  `isinstance`) : `True` et `False` sont des `int` en Python, donc
  `isinstance` laisserait passer un vecteur de booléens.
- **`similarity` calculée dans l'adaptateur** : l'API et le front n'ont pas
  à connaître la métrique de ChromaDB. Si la métrique change, seul
  `_distance_to_similarity` est à modifier.
- **Métadonnées à plat** : ChromaDB n'accepte que des valeurs simples
  (texte, nombre, booléen) et refuse un dictionnaire imbriqué
  (`ValueError`). La boîte englobante est donc écrite en quatre champs
  `bbox_*`, avec `has_bbox` pour filtrer les objets qui en ont une.
