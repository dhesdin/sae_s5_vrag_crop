# Essai 12 : métriques d'inférence (temps, tokens/s)

**Date :** 15/12/2026, à l'IUT
**Objectif :** exigence 6 du sujet (« temps d'inférence, nombre de tokens générés/seconde, score de similarité cosinus brut »), et question restée ouverte à l'essai 10 : la lenteur vient-elle du serveur ou de réponses plus longues ?
**Configuration :** `qwen3-vl:8b-instruct`, température 0, sortie structurée (schéma `ImageDescription` envoyé en `format`), `embeddinggemma:latest`, serveur Ollama de l'IUT, application dans Docker
**Code testé :** branche `feature/inference-metrics`

## Ce qui est mesuré

| Métrique | Source | Affichage |
| --- | --- | --- |
| Temps d'inférence du VLM | `total_duration` d'Ollama (serveur, chargement du modèle compris) | sous la barre d'indexation, et moyenne dans l'alerte de fin |
| Tokens générés, tokens/s | `eval_count`, `eval_count / eval_duration` | idem |
| Temps de recherche | `perf_counter` dans l'API (embedding de la requête + requête Chroma), en-tête `Server-Timing` | sous chaque réponse |
| Similarité cosinus brute | `1 - d/2` (vecteurs normalisés) | « Score » de chaque résultat |

Un embedding ne génère pas de token : les tokens/s n'existent que pour le VLM, à l'indexation.

## Recherche

| Mesure | Valeur |
| --- | --- |
| 1re recherche après démarrage du backend | 1,84 s (`server-timing: search;dur=1841.0`) |
| Recherche suivante | 0,12 s (`server-timing: search;dur=116.0`) |

## Indexation de 4 images

Les entrées de 4 images ont été supprimées de l'index (`collection.delete(where={"image": {"$in": [...]}})`, backend arrêté), puis le bouton « Indexer » a été lancé. Résultat : 4 indexées, 26 déjà présentes, 0 en échec. Mesures relevées avec `GET /indexing/` (champ `metrics`) :

| Image | Durée | Tokens générés | Tokens/s | Génération (tokens / vitesse) | Hors génération |
| --- | --- | --- | --- | --- | --- |
| `bench_2.jpg` | 32,5 s | 176 | 22,8 | 7,7 s | 24,8 s |
| `bicycle_0.jpg` | 37,8 s | 323 | 22,7 | 14,2 s | 23,6 s |
| `car_0.jpg` | 49,6 s | 556 | 22,3 | 24,9 s | 24,7 s |
| `beach_1.jpg` | 57,2 s | 716 | 22,1 | 32,4 s | 24,9 s |
| **Moyenne** | **44,3 s** | **443** | **22,5** | | **24,5 s** |

## Constats

1. **La vitesse de génération est stable** : 22,1 à 22,8 tokens/s sur les 4 images. Pendant l'essai, le serveur n'était pas plus lent pour une image que pour une autre.
2. **Le temps d'une image ≈ 24 s fixes + tokens ÷ 22,5.** La partie fixe (lecture de l'image et du prompt, chargement éventuel du modèle) représente 43 % (`beach_1`) à 76 % (`bench_2`) du temps. Raccourcir les réponses ne fait gagner que sur la partie variable.
3. **`beach_1.jpg` s'indexe maintenant** (716 tokens, 57 s), alors qu'elle échouait à l'essai 10 sur une boucle de répétition (JSON coupé après 387 lignes, 150 s). Explication la plus probable : la sortie structurée sur le bouton (PR #40, 10/12), postérieure à l'essai 10 (09/12).
4. **Retour sur l'essai 10** (124 s par image en moyenne, contre 44 s ici) : avec la même vitesse et la même partie fixe, 124 s correspondraient à environ 2 250 tokens par image. Sans mesure des tokens à l'essai 10, on ne peut pas trancher entre réponses plus longues et charge du serveur. Les métriques permettront de trancher au prochain run complet.
5. **Limite de génération (`num_predict`)** : la plus longue réponse réussie fait 716 tokens. Une limite autour de 1 500 tokens couperait une boucle de répétition à environ 1 min 30, sans toucher les réponses normales. À valider sur un run complet.

## Limites

- 4 images seulement : à refaire sur les 30 images pour des moyennes solides.
- La partie fixe n'est pas détaillée : `prompt_eval_duration` et `load_duration` ne sont pas remontés.
- Une image en échec n'a pas de métriques : l'erreur de parsing survient après la génération, et les mesures sont perdues.
- La moyenne des tokens/s est une moyenne des vitesses par image, non pondérée par le nombre de tokens.