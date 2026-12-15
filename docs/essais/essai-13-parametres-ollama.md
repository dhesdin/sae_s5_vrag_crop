# Essai 13 : paramètres des modèles Ollama (contexte, thinking)

**Date :** 15/12/2026, serveur Ollama de l'IUT (version 0.33.3)
**Objectif :** exigence 3 du sujet : connaître la dimension des embeddings, la fenêtre de contexte, la température et la gestion du mode thinking, et savoir ce qui se passe en cas de dépassement de contexte.
**Code testé :** branche `feature/ollama-model-params`

## Caractéristiques des modèles

Commandes (lecture seule) :

```bash
curl -s http://10.22.28.190:11434/api/show -d '{"model": "qwen3-vl:8b-instruct"}'
curl -s http://10.22.28.190:11434/api/show -d '{"model": "embeddinggemma:latest"}'
curl -s http://10.22.28.190:11434/api/ps     # modèles chargés, avec la fenêtre réellement utilisée
```

| | `qwen3-vl:8b-instruct` | `embeddinggemma:latest` |
| --- | --- | --- |
| Paramètres, quantification | 8,2 milliards, Q4_K_M | 308 millions, BF16 |
| `capabilities` | `completion`, `vision`, `tools` | `embedding` |
| `context_length` (maximum du modèle) | 262 144 | 2 048 |
| Fenêtre chargée (`/api/ps`) | 4 096 | 2 048 |
| `embedding_length` | 4 096 (interne) | **768** (dimension des vecteurs) |
| Paramètres du Modelfile | `temperature 1`, `top_k 20`, `top_p 0.95` | `num_ctx 2048` |

`/api/ps` indique `size_vram: 0` pour les deux modèles : ils tournent en mémoire centrale, sans GPU.

## Mode thinking

Requête texte minimale (`num_predict: 5`) :

| `think` | Réponse |
| --- | --- |
| `false` | HTTP 200, `"Bonjour ! 😊"`, champ `thinking` absent |
| `true` | **HTTP 400** `"qwen3-vl:8b-instruct" does not support thinking` |

Avec le code de la branche, `OllamaVLM(think=True)` lève `OllamaHTTPError` (400, même message). `think=False` + schéma JSON sur `bench_2.jpg` : réponse parsée, 176 tokens, 21,8 tokens/s.

## Taille du prompt d'indexation

Appel réel avec le prompt d'extraction et le schéma, `num_predict: 1` :

| Image | Taille | `prompt_eval_count` | Durée |
| --- | --- | --- | --- |
| `bench_2.jpg` | 667 × 1000 | 1 600 | 44,7 s |
| `beach_1.jpg` | 1000 × 666 | 1 600 | 45,4 s |

`done_reason` vaut `"length"` quand la génération s'arrête sur une limite (vérifié avec `num_predict: 5`).

## Constats

1. **La fenêtre utilisée est 4 096 tokens, pas 262 144.** Le modèle accepte 262 144 tokens, mais le serveur charge la valeur par défaut d'Ollama, puisque `num_ctx` n'est fixé ni dans le Modelfile ni dans nos requêtes.
2. **Un prompt d'indexation fait 1 600 tokens** : il reste environ 2 500 tokens pour la réponse. Une réponse normale en utilise 176 à 716 (essai 12). La boucle de répétition de `beach_1.jpg` à l'essai 10 (JSON de 387 lignes, 8 241 caractères, coupé) a très probablement rempli la fenêtre. D'où `OllamaTruncatedResponseError` sur `done_reason: "length"`.
3. **Le thinking ne peut pas être activé avec ce modèle** : l'application envoie `think: false` (`VCROP_VLM_THINK=false`). Avec `true`, chaque image serait refusée en HTTP 400.
4. **Le même appel a pris 44,7 s, puis 8,3 s** quelques minutes plus tard (génération complète de 176 tokens). Ollama garde en cache le prompt déjà traité (même image, mêmes consignes) : la partie fixe d'environ 24 s de l'essai 12 est le traitement du prompt (image comprise), et elle disparaît quand il est en cache.

## Complément : limite de génération (`num_predict`)

Même jour, branche `feature/vlm-num-predict`, `OllamaVLM` avec le schéma JSON, `think: false`, température 0, image `bench_2.jpg` :

| `num_predict` | Résultat | Durée |
| --- | --- | --- |
| 50 | `OllamaTruncatedResponseError` : `answer cut after 50 generated tokens (prompt: 1600 tokens): num_predict (50) or context window reached` | 32,8 s |
| 1 500 (valeur retenue) | réponse complète et parsable : 178 tokens, 22,8 tokens/s | 8,3 s (prompt en cache) |

Ollama s'arrête exactement à la limite et renvoie `done_reason: "length"`, comme pour une fenêtre pleine : la même détection sert pour les deux cas, et l'image est sautée. Avec 1 500, une réponse correcte (176 à 716 tokens, essai 12) n'est pas touchée.

## Limites

- Une seule version du serveur (0.33.3) : la fenêtre par défaut peut changer avec la version d'Ollama ou la configuration du serveur (`OLLAMA_CONTEXT_LENGTH`).
- Le dépassement réel de la fenêtre n'a pas été provoqué sur une image : `done_reason: "length"` a été vérifié avec `num_predict`, qui donne le même signal.
