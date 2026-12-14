# Essai 11 : réaction de l'application aux erreurs d'Ollama

**Date :** 14/12/2026
**Objectif :** répondre au test du sujet « Montrez comment votre système réagit si Ollama renvoie une erreur 500 »
**Méthode :** un faux serveur Ollama (`scripts/fake_ollama_error.py`) répond à toutes les requêtes avec la même erreur HTTP, avec le même corps qu'Ollama (`{"error": "..."}`). Le backend pointe vers lui via `VCROP_OLLAMA_URL`. Tout le reste est réel : Docker, API, front, index Chroma.
**Index de départ :** celui de l'essai 10 (29 images sur 30, `beach_1.jpg` absente)
**Code testé :** branche `feature/ollama-distinct-errors`

## Mise en place

```bash
docker compose up -d --build
docker run --rm -d --name fake-ollama --network sae_s5_vrag_crop_default sae_s5_vrag_crop-backend python scripts/fake_ollama_error.py 500
# dans .env : VCROP_OLLAMA_URL=http://fake-ollama:11500
docker compose up -d backend
```

Le faux serveur tourne dans un conteneur sur le réseau de Compose : le backend le joint par son nom (`fake-ollama`), sans modifier `docker-compose.yml`.

## Résultats

| Scénario | Réponse du faux serveur | Recherche : message affiché | Bouton « Indexer » |
| --- | --- | --- | --- |
| Erreur 500 | HTTP 500, `model requires more system memory (12.0 GiB) than is available (4.0 GiB)` | « Erreur du serveur Ollama (HTTP 500) : model requires more system memory (12.0 GiB) than is available (4.0 GiB) » | « Indexation terminée : 0 image indexée, 29 déjà présentes, 1 en échec ». `beach_1.jpg` est sautée, le run va jusqu'au bout. |
| Modèle introuvable | HTTP 404, `model 'demo' not found, try pulling it first` | « Modèle introuvable sur le serveur Ollama : model 'demo' not found, try pulling it first » | « Indexation interrompue » avec le même message : le run s'arrête. |
| Ollama injoignable | conteneur arrêté (`docker stop fake-ollama`) | « Serveur Ollama injoignable (réseau IUT requis) » | non testé |

Codes HTTP renvoyés par l'API (vérifiés par `tests/test_requests_router.py`) : 502 pour les deux premiers scénarios, 503 pour le troisième.

## Chemin de l'erreur (erreur 500, recherche)

1. Le faux serveur répond `500 {"error": "..."}`.
2. `httpx` lève `HTTPStatusError`. Le wrapper la convertit en `OllamaHTTPError(500, message)`, avec le message lu dans le champ `error`.
3. Le routeur `/requests/` répond 502 avec `detail` = « Erreur du serveur Ollama (HTTP 500) : … ».
4. Le front n'a pas de texte local pour le code 502 (`ERRORS_BY_STATUS`) : il affiche le `detail` du backend.

## Constats

1. **Aucun scénario ne fait planter l'application.** Chaque panne d'Ollama devient un message dans l'interface, et l'application reste utilisable : dès que le serveur revient, une nouvelle recherche fonctionne sans redémarrage.
2. **Le message nomme la cause.** Pour l'erreur 500, l'utilisateur lit la raison donnée par Ollama (mémoire insuffisante) au lieu d'un simple « Erreur 500 ». Les trois pannes ont trois messages différents : on sait si le serveur est éteint, si le modèle manque, ou si Ollama a échoué sur la requête.
3. **L'indexation ne traite pas toutes les erreurs de la même façon.**
   - Une erreur 500 ne concerne peut-être que cette image, ou elle est passagère : l'image est sautée, le run continue, et une relance reprendra seulement les images en échec (essai 7).
   - Un modèle introuvable ferait échouer toutes les images suivantes : le run s'arrête tout de suite au lieu d'accumuler des échecs.
   - Contrepartie : si le serveur renvoyait un 500 sur chaque requête, le run essaierait quand même toutes les images restantes. Ici, une seule image restait à indexer.
4. **Limites de l'essai.**
   - Le timeout (504) n'a pas été montré en direct, ni le serveur injoignable pendant l'indexation. Ces deux cas sont couverts par les tests automatiques (`test_read_timeout_raises_timeout_error`, `test_index_dataset_skips_image_on_timeout`, `test_index_dataset_stops_on_connection_error`).
   - Le message du faux serveur a été écrit par nous, au format d'Ollama : l'essai prouve que l'application traite correctement une erreur d'Ollama, pas qu'un vrai serveur Ollama saturé répondrait ce message.
