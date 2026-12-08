# Indexer un dossier d'images

L'indexation se fait **une seule fois par image**. C'est l'étape lente : le
VLM doit regarder chaque photo et la décrire.

## Lancer l'indexation du dataset

Depuis la racine du dépôt, avec un serveur Ollama joignable (celui de
l'IUT par défaut, ou celui de `VCROP_OLLAMA_URL`) :

```bash
python scripts/manual_dataset_index.py
```

Le script liste les images de `dataset/`, les indexe une par une et écrit
l'index ChromaDB dans `data/chroma` (collection `crop_embeddings`). Il
affiche les modèles et la température du VLM, une ligne par image avec sa
durée, puis un bilan :

```text
beach_0.jpg indexed in 49.4 seconds
...
Indexed: 30
Skipped (already indexed): 0
Failed: []
Total time: 1552.6 seconds
```

!!! note "Compter environ 26 minutes"
    Sur le serveur de l'IUT, les 30 images ont pris 1552,6 s, soit 51,8 s
    par image en moyenne (entre 35 et 73 s). Sortie complète :
    `docs/essais/essai-3-index-dataset.md`. Cet essai date d'avant la
    reprise : sa sortie n'a pas encore la ligne `Skipped`.

## Relancer après une interruption

Le script peut être relancé sans risque : chaque image déjà indexée en
entier est sautée et comptée dans `Skipped`. Sur l'index complet, une
relance saute les 30 images en 0,14 s (`docs/essais/essai-7-reprise-indexation.md`).

Une image est considérée comme indexée quand son entrée `nom:main` existe.
Cette entrée est écrite en dernier, donc une image coupée au milieu de
l'écriture n'est pas sautée : elle est réindexée.

!!! warning "Image coupée au milieu de l'écriture"
    La réindexation écrase les entrées qui ont le même id, mais une ancienne
    entrée d'objet peut rester si la nouvelle description contient moins
    d'objets. Pour un index propre après une telle coupure, supprimez le
    dossier `data/chroma` et relancez tout.

## Ce qui se passe pour chaque image

C'est la fonction `index_image` (`src/v_crop_rag/service/core.py`) qui fait
le travail :

1. le VLM reçoit l'image et le prompt d'extraction, et répond en JSON ;
2. la réponse est vérifiée par le parsing défensif et convertie en
   [`ImageDescription`](../technique/schema-donnees.md) ;
3. un embedding est calculé pour le décor, pour chaque objet détecté et pour
   le sujet principal ;
4. une fois **tous** les embeddings calculés, les entrées sont écrites dans
   l'index, le sujet principal en dernier.

Une image donne en général une dizaine d'entrées (11 mesurées sur
`market_0.jpg`). Le détail de ce qui est stocké est sur la page
[Stockage vectoriel](../technique/stockage.md).

## Quand une image échoue

`index_dataset` parcourt la liste et applique une règle simple :

- **image déjà indexée** (son entrée `nom:main` existe) : elle est sautée
  et notée dans `skipped` ;
- **réponse du VLM inutilisable** (JSON invalide, champ manquant, sujet
  principal vide) : l'image est sautée, notée dans `failed` avec la raison,
  et la boucle continue ;
- **toute autre erreur** (serveur injoignable, timeout, erreur d'embedding) :
  l'indexation s'arrête, car le problème touchera aussi les images
  suivantes.

Sur l'essai complet, aucune image n'a été sautée.

## Utiliser les fonctions depuis Python

```python
from pathlib import Path

from v_crop_rag.service.core import index_dataset
from v_crop_rag.service.dataset_loader import list_dataset_images

images = list_dataset_images(Path("dataset"))   # .jpg, .jpeg, .png, triés
result = await index_dataset(images, vlm, embedding, index)
# {"indexed": ["beach_0.jpg", ...], "skipped": [...], "failed": [("nom.jpg", "raison"), ...]}
```

`vlm`, `embedding` et `index` sont les adaptateurs du Bloc B (`OllamaVLM`,
`OllamaEmbedding`, `ChromaVectorIndex`). Le chemin du dataset est résolu
depuis la racine du dépôt (le dossier qui contient `pyproject.toml`). Le script
`scripts/manual_dataset_index.py` montre comment les construire.
