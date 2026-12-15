#### Sprint 3 - Recherche, évaluation et intégration V-CROP RAG

**Objectif du sprint**

Semaine du 23/11/2026. L'objectif est de rendre la recherche utilisable et mesurée : fonction de recherche testée, dataset complet indexé sur le serveur de l'IUT, résultats évalués sur des requêtes réelles, et contrat de réponse défini pour l'API et le frontend.

**User Stories**

- US 3.1.1 (Bloc A - ValentinD) : En tant que développeur, je peux vérifier par des tests unitaires que la recherche renvoie une ligne par image, classée par distance, limitée à k, avec des gardes sur les entrées invalides.

- US 3.1.2 (Bloc A - ValentinD) : En tant que développeur, je peux indexer les 30 images du dataset en un seul appel sur le serveur de l'IUT et conserver une sortie versionnée de l'essai (images indexées, images en échec, durées).

- US 3.1.3 (Bloc A - ValentinD) : En tant qu'utilisateur, je peux interroger le dataset indexé avec 10 requêtes texte et mesurer si l'image attendue apparaît dans les 3 premiers résultats.
  Les 10 requêtes sont écrites depuis `dataset/ground_truth.json` (`scripts/manual_eval_search.py`). Le facteur 10 (`k * ELEMENTS_PER_IMAGE`) reste une hypothèse : le nombre de doublons d'image parmi les éléments renvoyés n'a pas été compté.

- US 3.1.4 (Bloc A - ValentinD / Bloc C - MathysL) : En tant que développeur, je dispose d'un contrat de réponse de la recherche (liste de `{image, distance, matched}`) utilisable par l'API et le frontend.

- US 3.1.5 (Bloc B - FredericG) : En tant que développeur, je peux relancer l'indexation sans retraiter les images déjà indexées et sans conserver d'entrées obsolètes.
  `exists(id)` dans `BaseVectorIndex` et `ChromaVectorIndex` (détection du marqueur `{image}:main`), et `add` passe en `upsert` : réécrire un id remplace l'entrée au lieu d'être ignoré silencieusement (constat de l'essai IUT du 10/11).

- US 3.1.6 (Bloc C - MathysL) : à compléter par MathysL.
  Pistes issues des points de coordination, non confirmées : branchement de l'API sur la recherche, tests de temps.

- US 3.1.7 (Bloc B - FredericG) : En tant que développeur, je compare les éléments indexés avec une métrique adaptée aux embeddings de texte.
  Vérifier si les vecteurs d'`embeddinggemma` sont normalisés, configurer la collection ChromaDB en `cosine`, normaliser le texte avant embedding, et mesurer l'effet sur l'évaluation des 10 requêtes (US 3.1.3). À livrer avant l'indexation des 30 images (US 3.1.2) pour éviter une réindexation.

- US 3.1.8 (Bloc B - FredericG) : En tant que développeur, je distingue les erreurs Ollama (serveur injoignable, délai dépassé, erreur HTTP, modèle introuvable) afin que le pipeline puisse décider de sauter une image ou de s'arrêter.
Fait : PR #41 (exceptions, politique saut / arrêt, codes HTTP, messages dans le front) et `docs/essais/essai-11-erreurs-ollama.md`.
  Reprise de l'US 2.1.3, non terminée au sprint 2.

- US 3.1.9 (Bloc B - FredericG) : En tant qu'utilisateur, je vois dans l'interface le temps d'inférence et la vitesse de génération (tokens/s) du VLM à l'indexation, ainsi que le temps de chaque recherche (exigence 6 du sujet).
_Mise à jour du 15/12/2026 (Bloc B) : normalisation du texte, exceptions Ollama et métriques d'inférence livrées (233 tests au `make test`)._

**Livrables / DoR & DoD**

_Mise à jour du 26/11/2026 (Bloc A). `search_image`, `search_images` et la reprise de l'indexation sont mergés sur main (151 tests au `make test`)._

| Livrable | Statut | Preuve |
| -------- | ------ | ------ |
| Fonction `search_image` (recherche regroupée par image) | Fait | `service/core.py`, mergée sur main, CI verte. Gardes, embedding de la requête, `index.query` avec `k * ELEMENTS_PER_IMAGE` éléments (constante dans `config.py`, ajoutée avec l'accord de FredericG), regroupement par image, tri par distance, coupe à k. |
| Tests unitaires de `search_image` | Fait | `tests/test_core.py` : 9 tests avec faux embedding et faux index (une ligne par image, élément le plus proche conservé, coupe à k, `k * ELEMENTS_PER_IMAGE` demandé à l'index, gardes, troncature de la requête). |
| Fonction de service `search_images` | Fait | `service/search_service.py`, mergée (PR #24 et #25). Construit l'embedder et l'index une seule fois au premier appel, chemin de l'index depuis `ROOT_DIR`, `FileNotFoundError` si l'index est absent. 3 tests dans `tests/test_search_service.py`. Vrai appel sur le serveur IUT : « un ananas » donne market_0 et kitchen_0 aux rangs 1 et 2, `k = 30` renvoie les 30 images. |
| Indexation des 30 images sur le serveur IUT | Fait | `scripts/manual_dataset_index.py`, sortie dans `docs/essais/essai-3-index-dataset.md` : 30 indexées, 0 échec, 1552,6 s au total (51,8 s par image en moyenne, min 35,2 s, max 73,1 s). L'estimation de départ de 13 minutes était fausse. |
| Reprise de l'indexation (côté Bloc A) | Fait | `index_dataset` saute les images dont l'entrée `:main` existe (clé `skipped`), grâce à `exists` du Bloc B. Relance sur l'index complet : 30 images sautées en 0,14 s, `docs/essais/essai-7-reprise-indexation.md`. Limite : une image interrompue en cours de route est réindexée par-dessus ses anciens ids, des entrées de l'ancienne description peuvent rester (pas de suppression par image). |
| Évaluation sur 10 requêtes | Fait | `scripts/manual_eval_search.py`, sorties dans `docs/essais/essai-4-evaluation.md` à `essai-6-diagnostic-lampadaire.md` : image attendue dans le top 3 pour 9 requêtes sur 10. Temps par requête : environ 1,7 s pour la première, 0,12 à 0,28 s ensuite. Limites : « un scooter » (vocabulaire, « un motocycle » retrouve 2 images sur 2) et « un réverbère » (non expliqué, « un lampadaire noir » le retrouve au rang 1). |
| Contrat de réponse de la recherche | Fait | Format {image, distance, matched}. D'après MathysL (26/11) : POST /requests/ avec {"query", "k"} (k à 5 par défaut), réponse en liste de {rank, image, distance, matched} (rang 1 = meilleure image), erreurs en 422 (requête vide ou k invalide), 503 (Ollama injoignable) et 500 (index absent). Branche mlevitre/RequestRouter, non mergée à ce stade. Essai de bout en bout réalisé. |
| (Bloc B) `exists(id)` dans l'interface et l'implémentation ChromaDB | Fait (branche `feature/storage-exists-upsert`) | `storage/base.py`, `storage/chroma.py`. Tests unitaires (id trouvé / absent, types et valeurs invalides) et d'intégration (avant / après `add`, après redémarrage). `FakeIndex` de `tests/test_core.py` adapté avec l'accord de ValentinD. 137 tests passent au 23/11 |
| (Bloc B) `add` en `upsert` | Fait | Test d'intégration : deux `add` sur le même id donnent une seule entrée, avec les dernières métadonnées. |
| (Bloc B) Normalisation des vecteurs `embeddinggemma` | Fait | `scripts/embedding_similar_test.py` : norme de chaque vecteur ≈ 1, les vecteurs sont normalisés |
| (Bloc B) Collection ChromaDB en métrique cosinus | Abandonné (inutile) | Vecteurs normalisés : L2² = 2 − 2·cos, donc le classement L2 est identique au classement cosinus. Pas de migration de collection |
| (Bloc B) Comparaison L2 / cosinus sur les 10 requêtes | Sans objet | Même raison : les deux métriques donnent le même ordre, donc le même top 3 |
| (Bloc B) Normalisation du texte avant embedding | Fait | PR #39 : `OllamaEmbedding.embed` regroupe les espaces, tabulations et retours à la ligne (`" ".join(text.split())`), 6 tests. Constat du 23/11 : « Un vélo rouge » suivi d'espaces donnait un autre vecteur. 0 texte sur 251 concerné dans l'index : pas de réindexation |
| (Bloc B) Délai d'attente Ollama configurable | Fait (branche `feature/configurable-timeouts`) | `VCROP_SEARCH_TIMEOUT_S` (10 s) et `VCROP_INDEXING_TIMEOUT_S` (300 s), lus dans `config.py`, refusés au démarrage s'ils ne sont pas des nombres > 0. Scripts, `.env.example`, `docker-compose.yml` et doc à jour, 6 tests. Constat IUT du 10/11 : premier appel VLM > 60 s (`httpx.ReadTimeout`), même appel en 24,4 s avec un délai augmenté |
| (Bloc B) Exceptions Ollama distinctes | Fait | PR #41 : `OllamaConnectionError`, `OllamaTimeoutError`, `OllamaHTTPError` (code et message d'Ollama), `OllamaModelNotFoundError` (404). 6 tests dans `tests/test_ollama_wrapper.py` |
| (Bloc B / Bloc A) Politique d'erreurs | Fait | PR #41 : à l'indexation, délai dépassé ou erreur HTTP → image sautée ; serveur injoignable ou modèle introuvable → arrêt. À la recherche : 503, 504, 502 avec le message d'Ollama. Démo avec un faux serveur Ollama : `docs/essais/essai-11-erreurs-ollama.md` |
| (Bloc B) Score de similarité affichable | Fait | PR #27 : `similarity = 1 − distance / 2` (1 = identique), calculé dans `ChromaVectorIndex.query` et renvoyé par `search_image` |
| (Bloc B) Température du VLM configurable | Fait | PR #33 : `VCROP_VLM_TEMPERATURE` (0 par défaut), validée dans [0, 1] et envoyée à Ollama. `docs/essais/essai-9-temperature.md` |
| (Bloc B, avec Blocs A et C) Indexation depuis l'interface, en tâche de fond | Fait | PR #36 : bouton « Indexer », `POST` / `GET /indexing/` (202, 409, 500), barre de progression, alerte de fin. Essai complet à l'IUT : `docs/essais/essai-10-indexation-bouton.md` (29 images sur 30, 62 min) |
| (Bloc B) Limiter la génération du VLM | Fait (branche `feature/vlm-num-predict`), à valider sur un run complet | Essai 10 : boucle de répétition sur `beach_1.jpg` (JSON de 387 lignes). Essai 12 : avec la sortie structurée (PR #40), `beach_1` s'indexe (716 tokens). `num_predict: 1500` envoyé à Ollama (`VCROP_VLM_NUM_PREDICT`), réponse coupée détectée (`OllamaTruncatedResponseError`, image sautée, limite nommée dans le message). Vérifié à l'IUT (complément de l'essai 13) : coupe exacte à 50 tokens, réponse normale inchangée à 1 500. 8 tests |
| (Bloc B, avec Bloc A) Sortie structurée sur l'indexation du bouton | Fait | PR #40 : le schéma `ImageDescription` est envoyé en `format` à Ollama (le travail de ValentinD n'était branché que sur le script) |
| (Bloc B) Métriques d'inférence dans l'interface | Fait (branche `feature/inference-metrics`) | Temps d'inférence et tokens/s du VLM par image (`eval_duration`, `GenerationMetrics`, `GET /indexing/`), temps de recherche (en-tête `Server-Timing`), affichés dans le front. 11 tests. `docs/essais/essai-12-metriques-inference.md` : 22,5 tokens/s stable, environ 24 s fixes par image |
| (Bloc B) Mode thinking, fenêtre de contexte, streaming | Fait (branche `feature/ollama-model-params`) | `think` envoyé à Ollama (`VCROP_VLM_THINK`, `false` par défaut : `qwen3-vl:8b-instruct` refuse `true` en HTTP 400). Réponse coupée (`done_reason: "length"`) détectée : `OllamaTruncatedResponseError`, image sautée. Fenêtre chargée de 4 096 tokens, prompt d'indexation de 1 600 tokens, choix sans streaming documentés dans `choix-techniques.md`. 22 tests. `docs/essais/essai-13-parametres-ollama.md` |
| (Bloc B, avec Bloc A) Hyperparamètres de la recherche dans `.env` | Fait (branche `feature/hyperparams-env`) | `VCROP_ELEMENTS_PER_IMAGE` (10), `VCROP_MAX_QUERY_LENGTH` (100) et `VCROP_LABEL_BONUS` (0,1, déplacé de `core.py` vers `config.py`), refusés au démarrage s'ils sont invalides. `nan` refusé aussi pour les délais. `.env.example`, `docker-compose.yml` et doc à jour, 16 tests |
| (Bloc B) Documentation technique à jour | Fait (branche `docs/bloc-b-update`) | Tableaux des erreurs corrigés (504 et 502 manquaient, « erreur HTTP → 503 » était faux ; un timeout saute l'image au lieu d'arrêter l'indexation). API d'indexation (`POST` / `GET /indexing/`, champ `metrics`) et en-tête `Server-Timing` décrits. Essais 10 à 13 résumés dans `essais.md`. Choix de conception du Bloc B (`architecture.md`) et du stockage (`stockage.md`) à la place des TODO |
| (Bloc B, avec Bloc A) Seuil de similarité : une requête peut n'avoir aucune réponse | Fait (branche `feature/similarity-threshold`) | Essai 16 (`scripts/manual_similarity_threshold.py`, 55 requêtes valides et 48 absurdes envoyées à l'API) : médianes 0,666 / 0,491, P95 de l'absurde 0,593. Seuil appliqué à 0,60 (`VCROP_MIN_SIMILARITY`, `min_similarity` de `search_image`) : 96 % de l'absurde sans résultat, 84 % des valides gardées, vérifié avec le nouveau code. Image attendue au rang 1 pour 67 % des requêtes valides, dans le top 5 pour 85 %. 16 tests |
| Lignes Bloc C (MathysL) | À compléter | à compléter par MathysL |