# Essai 14 : qwen3-vl (dense) contre gemma4 (MoE) pour l'extraction

**Date :** 15/12/2026, à l'IUT, serveur Ollama partagé (version 0.33.3)
**Objectif :** comparer le VLM actuel `qwen3-vl:8b-instruct` à `gemma4:26b`, un modèle mixture of experts, en vitesse et en qualité d'extraction. Essai ponctuel : le code du projet n'a pas été modifié.

## Modèles

| | `qwen3-vl:8b-instruct` | `gemma4:26b` |
| --- | --- | --- |
| Architecture | dense | mixture of experts |
| Paramètres totaux / actifs | 8,2 milliards / 8,2 milliards | 25,2 milliards / environ 3,8 milliards |
| Quantification | Q4_K_M | Q4_K_M |
| Mode thinking | non | oui, désactivé ici (`think: false`) |

## Protocole

- 6 images : `market_0`, `kitchen_0`, `terace_2`, `bicycle_2`, `desktop_0`, `beach_1`.
- Même prompt, même schéma JSON en `format`, température 0, `think: false` pour les deux.
- Un appel de chauffe par modèle, non compté. Puis les 6 images avec qwen3-vl, puis les 6 avec gemma4.
- Recherche : un index temporaire par modèle, même embedding (`embeddinggemma`), 4 requêtes, k = 3.

## Résultats

| Mesure | qwen3-vl | gemma4 |
| --- | --- | --- |
| JSON valides | 6 / 6 | 6 / 6 |
| Vitesse de génération | 22 tokens/s, stable | 6 tokens/s sur 4 images, 34 tokens/s sur 2 |
| Tokens lus par image (image + prompt) | environ 1 600 | environ 820 |
| Tokens générés par image | environ 620 | environ 830 |
| Objets avec une couleur | 0 / 45 | 47 / 47 |
| Requêtes réussies (top 3) | 3 / 4 | 4 / 4 |

## Constats

1. Les deux modèles rendent un JSON valide sur les 6 images, y compris `beach_1`, qui bouclait à l'essai 10.
2. gemma4 encode l'image avec deux fois moins de tokens, mais écrit des réponses plus longues.
3. La vitesse de gemma4 a changé d'un facteur 5,6 dans la même session, après un rechargement du modèle par le serveur. qwen3-vl est resté stable.
4. gemma4 donne une couleur à chaque objet, qwen3-vl à aucun. gemma4 se trompe pourtant sur `bicycle_2` : vélo bleu au lieu de noir.
5. L'écart de recherche (4 contre 3) ne veut rien dire : avec 6 images et k = 3, la moitié de l'index est dans le top 3. Les deux hits de gemma4 au rang 3 viennent de textes sans rapport avec la requête.

## Hypothèses (non vérifiées)

- Les 6 tokens/s de gemma4 viennent de la charge du serveur partagé, et les 34 tokens/s de sa vitesse à vide. C'est cohérent avec ses 3,8 milliards de paramètres actifs, contre 8,2 pour qwen3-vl.
- La lecture du prompt de qwen3-vl était en cache après une indexation juste avant : ses temps sont avantagés.

## Limites

- 6 images, 4 requêtes et une seule passe : pas de conclusion possible.
- Les deux modèles n'ont pas tourné dans les mêmes conditions de charge.
- La justesse des bounding boxes n'a pas été vérifiée.

## Conclusion

Le MoE peut générer plus vite que notre modèle dense, mais sur un serveur partagé la charge pèse autant que l'architecture. Pour trancher, il faudrait une mesure en alternant les deux modèles image par image, sur plusieurs passes.

Fichiers bruts (script, réponses, mesures) dans un dossier temporaire local, non versionnés.