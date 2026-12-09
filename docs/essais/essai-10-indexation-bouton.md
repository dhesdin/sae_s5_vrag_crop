# Essai 10 : indexation complète depuis le bouton, température 0

**Date :** 09/12/2026, à l'IUT
**Lancement :** bouton « Indexer » de l'interface (`POST /indexing/`), application dans Docker
**Configuration :** `qwen3-vl:8b-instruct`, température 0, `embeddinggemma:latest`, serveur Ollama de l'IUT
**Index de départ :** vide (`data/chroma` supprimé avant l'essai)

## Run 1 : indexation complète

| Mesure | Valeur |
| --- | --- |
| Début / fin | 08:52 / 09:55 (environ 1 heure) |
| Images | 30 |
| Indexées | 29 |
| En échec | 1 (`beach_1.jpg`) |
| Temps par image indexée | moyenne 123,9 s, médiane 103,3 s, min 57,8 s (`bench_2.jpg`), max 329,5 s (`terace_1.jpg`) |

Échec de `beach_1.jpg`, au bout de 150 s :

```
beach_1.jpg FAILED JSON is invalid : Expecting ',' delimiter: line 387 column 6 (char 8241)
```

La réponse du VLM fait 387 lignes et se termine par une énumération coupée (« des chais… ») : le modèle est entré dans une boucle de répétition et le JSON n'a jamais été refermé.

Une recherche lancée pendant l'indexation (`POST /requests/` à 09:50:26) a répondu en 200 : l'application reste utilisable.

## Run 2 : relance sur l'index existant

- Les 29 images indexées au run 1 sont sautées (`already indexed`).
- `beach_1.jpg` est réessayée : même échec après 154 s, au même caractère (8241).

## Constats

1. La reprise fonctionne depuis le bouton : seules les images absentes de l'index sont retraitées.
2. À température 0, la sortie est déterministe : l'échec de `beach_1.jpg` se reproduit à l'identique. Relancer ne sert à rien tant que la configuration ne change pas.
3. La durée moyenne par image est 2,4 fois celle de l'essai 3 (température 1 : 51,8 s par image, 30 sur 30). Ces données ne permettent pas de séparer les causes possibles : charge du serveur partagé, ou réponses plus longues à température 0. Il faudrait le nombre de tokens générés (`eval_count`).
4. Le temps par image augmente en fin de run (`market_2` : 192 s, `terace_*` : 227 à 330 s).

