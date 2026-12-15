# Essai 15 : vitesse de génération, qwen3-vl contre gemma4, ordre alterné
 
**Date :** 15/12/2026, 15:01 à 15:16, à l'IUT, serveur Ollama partagé (version 0.33.3)
**Objectif :** refaire la mesure de vitesse de l'essai 14, où gemma4 avait varié de 6 à 34 tokens/s, dans des conditions aussi égales que possible. Pas d'étape de recherche. Le code du projet n'a pas été modifié.
 
## Protocole
 
- Mêmes 6 images qu'à l'essai 14, même prompt, même schéma JSON, température 0, `think: false`, `num_predict: 1500` (valeur de l'application).
- Un appel de chauffe par modèle, non compté.
- Modèles alternés image par image, sur deux passes : qwen puis gemma en passe 1, gemma puis qwen en passe 2.
- Avant chaque appel, relevé des modèles chargés sur le serveur (`/api/ps`).
 
## Résultats
 
| Mesure | qwen3-vl:8b-instruct (dense) | gemma4:26b (MoE) |
| --- | --- | --- |
| Vitesse de génération, médiane [min - max] | 22,2 tokens/s [22,0 - 22,6] | 33,6 tokens/s [31,6 - 34,4] |
| Tokens lus par image (image + prompt) | environ 1 600 | environ 820 |
| Temps de lecture, sans cache | 23,8 s | 11,7 s |
| Tokens générés par image | environ 610 | environ 880 |
| Temps par image, sans cache (passe 1) | 52 s | 38 s |
| Temps par image, avec cache (passe 2) | 26,6 s | 26,4 s |
 
Les 24 appels ont réussi, aucune réponse n'a été coupée par `num_predict`, aucun rechargement de modèle pendant la mesure.
 
## Constats
 
1. gemma4 génère environ 1,5 fois plus vite que qwen3-vl, sur les deux passes et dans les deux ordres. Les plages ne se recouvrent pas.
2. Le régime à 6 tokens/s de l'essai 14 ne s'est pas reproduit, alors que les deux modèles étaient chargés en même temps.
3. gemma4 lit l'image avec deux fois moins de tokens, donc deux fois moins de temps de lecture.
4. gemma4 écrit des réponses plus longues. Quand le prompt est en cache, ça compense sa vitesse : les deux modèles prennent alors le même temps par image.
 
## Hypothèses (non vérifiées)
 
- La vitesse de gemma4 vient de ses environ 3,8 milliards de paramètres actifs, contre 8,2 milliards pour qwen3-vl.
- Les 6 tokens/s de l'essai 14 venaient de la charge du serveur à ce moment-là.
- Une vraie indexation (images jamais vues) ressemble à la passe 1, sans cache : c'est là que gemma4 est le plus avantagé.
 
## Conclusion
 
Sur ce serveur, gemma4:26b génère environ 1,5 fois plus vite que qwen3-vl:8b-instruct, et indexe une image nouvelle plus vite (38 s contre 52 s). C'est cohérent avec son architecture MoE. Limites : une seule session de 15 minutes, 6 images, et la qualité de description n'est pas comparée ici (voir l'essai 14). gemma4 occupe aussi trois fois plus de mémoire (environ 18 Go contre 6).
 
Fichiers bruts dans un dossier temporaire local, non versionnés.
 