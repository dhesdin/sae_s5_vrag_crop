# Rechercher une image

Une fois le dataset [indexé](indexation.md), on peut interroger l'index avec
une phrase courte en français : « un vélo bleu », « un mur rose »,
« des îlots rocheux dans une eau turquoise ».

## Comment ça marche

La recherche n'appelle **pas** le VLM. Le texte de la requête est
simplement transformé en vecteur par le même modèle d'embedding que celui de
l'indexation (`embeddinggemma`), puis comparé aux vecteurs stockés. C'est ce
qui la rend rapide : de l'ordre de 0,1 à 0,3 s par requête, contre presque
une minute par image à l'indexation.

Les étapes, dans `search_image` (`src/v_crop_rag/service/core.py`) :

1. la requête est nettoyée et coupée à 100 caractères ;
2. elle est transformée en vecteur ;
3. ChromaDB renvoie les `k × 10` éléments les plus proches (une image
   produit une dizaine d'entrées, plusieurs peuvent ressembler à la
   requête) ;
4. les éléments sont classés par distance, avec un bonus de 0,1 quand le
   label d'un objet est un mot entier de la requête (« vélo » dans « un vélo
   bleu ») ;
5. ils sont regroupés par image, en gardant pour chacune son élément le
   mieux classé, et on garde au plus `k` images.

## Lancer une recherche

### Depuis l'interface web

Une fois l'application lancée (voir
[Déploiement applicatif](../technique/deploiement.md)), ouvrir
<http://localhost:8080>, taper la requête et valider. L'interface demande
5 images à l'API et affiche pour chacune son rang, sa vignette, son score
et le texte de l'élément trouvé (voir [Comprendre un résultat](resultats.md)).

### Depuis l'API

```bash
curl -X POST localhost:8000/requests/ -H "Content-Type: application/json" -d '{"query":"un ananas","k":3}'
```

`k` vaut 5 par défaut et doit être au moins 1. La documentation interactive
générée par FastAPI est sur <http://localhost:8000/docs>.

### Avec le script d'évaluation

Le script d'évaluation enchaîne 10 requêtes sur l'index de `data/chroma` :

```bash
python scripts/manual_eval_search.py
```

### Depuis Python

```python
from v_crop_rag.service.search_service import search_images

results = await search_images("un vélo bleu", k=3)
```

`search_images` construit elle-même le client Ollama, l'embedder et l'index
de `data/chroma` au premier appel, puis les réutilise. C'est la fonction
qu'appelle l'API. Pour fournir ses propres objets (tests, autre index),
`search_image` (`service/core.py`) les prend en paramètres :

```python
from v_crop_rag.service.core import search_image

results = await search_image("un vélo bleu", embedding, index, k=3)
```

Ce que renvoie la fonction est décrit dans
[Comprendre un résultat](resultats.md#resultat-dune-recherche).

## Écrire une bonne requête

Les éléments indexés sont des textes courts, du type
« ananas jaune dans un bac » ou « mur rose pâle ». Les requêtes qui marchent
le mieux leur ressemblent :

- **nommer l'objet et sa couleur** : « un lampadaire » échoue, alors que
  « un lampadaire noir » retrouve la bonne image au rang 1 ;
- **utiliser le mot que le VLM aurait choisi** : « un scooter » ne retrouve
  qu'une des deux images attendues, « un motocycle » retrouve les deux ;
- **rester court** : au-delà de 100 caractères, la requête est coupée sans
  prévenir (l'interface ne limite pas la saisie) ;
- **nommer l'objet avec le mot exact** : si un mot de la requête est le
  label d'un objet indexé, cet objet gagne un bonus de classement. Le mot
  doit être identique : « vélos » ne profite pas du label « vélo ».

Ces constats viennent de très peu de cas (voir
[Essais et mesures](../technique/essais.md)), ce sont des pistes plutôt que
des règles.

## Erreurs possibles

| Situation | Erreur en Python | Réponse de l'API | Message de l'interface |
|---|---|---|---|
| requête vide ou faite d'espaces | `ValueError` | 422 | « Requête invalide » |
| `k` inférieur à 1 | `ValueError` | 422 | « Requête invalide » |
| `query` n'est pas une chaîne | `TypeError` | 422 (validation FastAPI) | « Requête invalide » |
| `k` n'est pas un entier | `TypeError` (un booléen est refusé) | converti par Pydantic quand c'est possible (`true` devient 1, `"3"` devient 3), sinon 422 | - |
| serveur Ollama injoignable | `OllamaConnectionError` | 503 | « Serveur Ollama injoignable (réseau IUT requis) » |
| pas d'index (`data/chroma/chroma.sqlite3` absent) | `FileNotFoundError` | 500 | « Index de recherche absent (lancer l'indexation) » |
| API éteinte ou refusée par le navigateur | - | - | « API injoignable (backend lancé ?) » |
