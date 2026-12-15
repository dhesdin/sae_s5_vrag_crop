# Essais et mesures

Tous les chiffres de cette page viennent d'essais lancés sur le serveur Ollama
de l'IUT, avec `qwen3-vl:8b-instruct` et `embeddinggemma:latest`. Les sorties
brutes sont versionnées dans `docs/essais/` du dépôt : chaque chiffre peut
être vérifié.

## 1. Premier essai sur une image (10/11/2026)

Script : `scripts/manual_index_test.py`, image `market_0.jpg`.
Sorties : `essai-1-timeout-vlm.md`, `essai-index-image-2026-11-10.md`.

| Mesure | Valeur |
|---|---|
| Dimension des vecteurs | 768 |
| Norme d'un vecteur | 0,9999999 (donc normalisés) |
| Temps du VLM pour une image | 24 s |
| `index_image` complet | 11 entrées en 26 s |
| Relance sur la même image | 8 entrées : le VLM n'est pas déterministe |

Le premier passage a échoué : le timeout par défaut du wrapper (60 s) est
trop court pour le premier appel au VLM, le temps que le modèle se charge.
Les scripts suivants passent `timeout_s=300`.

## 2. Indexation des 30 images

Script : `scripts/manual_dataset_index.py`. Sortie : `essai-3-index-dataset.md`.

| Mesure | Valeur |
|---|---|
| Images indexées | 30 sur 30 |
| Échecs | 0 |
| Temps total | 1552,6 s (environ 26 min) |
| Moyenne par image | 51,8 s |
| Plus rapide / plus lente | 35,2 s (`bench_1`) / 73,1 s (`market_2`) |

Une image coûte en moyenne deux fois plus que sur `market_0.jpg` au premier
essai. L'estimation de départ (13 minutes pour le dataset, à partir des 24 s
du premier essai) était donc fausse. Les images les plus chargées (cuisines,
marchés, établis) sont les plus lentes, ce qui colle avec un VLM qui décrit
plus d'objets ; ce lien n'a pas été mesuré précisément.

## 3. Évaluation de la recherche sur 10 requêtes

Script : `scripts/manual_eval_search.py`. Sortie : `essai-4-evaluation.md`.

Les 10 requêtes ont été écrites à la main à partir de
`dataset/ground_truth.json`, qui décrit le contenu attendu de chaque image.
Pour chaque requête, on regarde si une image attendue apparaît dans les 3
premiers résultats (`k = 3`).

| Requête | Image attendue | Rang | Distance | Élément trouvé |
|---|---|---|---|---|
| un ananas | `kitchen_0`, `market_0` | 1 | 0,531 | ananas jaune dans un bac |
| un scooter | `terace_2`, `car_0` | 2 | 0,954 | moto gris stationnée |
| un réverbère | `bicycle_2` | absent | - | - |
| un mètre ruban | `workbench_2` | 1 | 0,855 | ruban à mesurer jaune |
| une voiture de sport rouge | `car_2` | 1 | 0,483 | une voiture rouge Dodge Challenger |
| un vélo bleu | `bicycle_1` | 1 | 0,459 | un vélo bleu appuyé contre un mur |
| un parasol multicolore | `beach_1` | 1 | 0,415 | un parasol coloré sur une plage de sable |
| un sous-bois d'automne | `bench_1` | 1 | 0,690 | un banc en bois dans une forêt d'automne |
| des îlots rocheux dans une eau turquoise | `beach_0` | 1 | 0,603 | mer turquoise, petites îles rocheuses à l'horizon |
| un mur rose | `bicycle_0` | 1 | 0,364 | mur rose pâle |

**Résultat : 9 requêtes sur 10 ont une image attendue dans le top 3**, dont 8
au rang 1.

Temps de réponse : environ 1,7 s pour la première requête (le modèle
d'embedding démarre), puis 0,12 à 0,28 s.

Ce qui marche bien : des détails qui ne sont pas le sujet de la photo sont
retrouvés (le mètre ruban sur un établi, l'ananas dans un marché), et les
requêtes de décor aussi (« un sous-bois d'automne », « des îlots rocheux »).

## 4. Diagnostics sur les échecs

Sorties : `essai-5-variantes-vocabulaire.md`, `essai-6-diagnostic-lampadaire.md`.

**« un scooter »** : problème de vocabulaire. Le VLM a écrit « moto » et
« motocycle ». Avec la requête « un motocycle », les deux images attendues
sortent aux rangs 1 et 2.

**« un réverbère »** : échec pas complètement expliqué.

| Requête | Rang de `bicycle_2` | Distance |
|---|---|---|
| un réverbère | absent | - |
| un lampadaire | absent (des lampes de bureau et de salon passent devant) | - |
| un lampadaire noir | 1 | 0,489 |
| lampadaire noir éteint (texte exact indexé) | 1 | 0,0 |

Le texte exact donne une distance nulle et le rang 1 : la chaîne
indexation, stockage, recherche est saine. L'hypothèse est que la couleur et
l'état font partie du texte indexé, et qu'une requête réduite au nom de
l'objet s'en éloigne trop. Elle repose sur deux cas seulement et n'a pas été
testée plus largement.

## 5. Reprise de l'indexation

Sortie : `essai-7-reprise-indexation.md`.

Relance de `scripts/manual_dataset_index.py` sur l'index complet des 30
images : les 30 sont sautées (`Skipped (already indexed): 30`), aucune
n'est réindexée, en 0,14 s au total. Cet essai vérifie qu'une image complète
est bien reconnue ; il ne teste pas une coupure au milieu d'une image.

## 6. Recherche de bout en bout par l'API (26/11/2026)

Sortie : `essai-8-api.md`.

Requête « un ananas » avec `k = 3` envoyée à `POST /requests/` (API lancée
avec `python -m backend.main`, vrai index) : `market_0` et `kitchen_0` aux
rangs 1 et 2, avec les mêmes distances que l'appel direct de
`search_images`. Rang 3 : `desktop_0` (« plante vert »), un faux positif.
La première requête a pris environ 2 s (démarrage à froid).

## 7. Température du VLM

Sortie : `essai-9-temperature.md`. Script : `scripts/manual_vlm_test.py`,
image `desktop_0.jpg`.

| Température | Deux appels successifs |
|---|---|
| 0 | sorties identiques (`diff` vide) |
| 1 | sorties différentes : labels (« laptop » / « ordinateur portable »), objets, boîtes et longueur de la réponse (1800 / 1611 caractères) |

La température 0 est donc gardée par défaut. Une seule image a été testée,
et l'index de `data/chroma` utilisé par les autres essais a été construit
avant ce réglage.

## 8. Indexation complète depuis le bouton (09/12/2026)

Sortie : `essai-10-indexation-bouton.md`. Bouton « Indexer » de
l'interface, application dans Docker, température 0, index vide au départ.

| Mesure | Valeur |
|---|---|
| Images indexées | 29 sur 30 |
| Échec | `beach_1.jpg` : JSON invalide après 387 lignes |
| Durée totale | environ 1 heure |
| Temps par image | moyenne 123,9 s, médiane 103,3 s, de 57,8 s à 329,5 s |

`beach_1.jpg` a échoué sur une boucle de répétition : le VLM a énuméré des
objets jusqu'à ce que le JSON soit coupé. À la relance, les 29 images
indexées sont sautées et `beach_1.jpg` échoue au même caractère : à
température 0, relancer ne change rien. Une recherche lancée pendant
l'indexation a répondu normalement. Le temps moyen est 2,4 fois celui du
§2, sans qu'on puisse dire si la cause est la charge du serveur ou des
réponses plus longues : les tokens n'étaient pas encore mesurés.

## 9. Réaction aux erreurs d'Ollama (14/12/2026)

Sortie : `essai-11-erreurs-ollama.md`. Un faux serveur Ollama
(`scripts/fake_ollama_error.py`) répond toujours la même erreur ; tout le
reste est réel (Docker, API, front, index).

| Panne | Recherche | Indexation |
|---|---|---|
| HTTP 500 (mémoire insuffisante) | 502, « Erreur du serveur Ollama (HTTP 500) : model requires more system memory... » | l'image est sautée, le run va au bout |
| HTTP 404 (modèle introuvable) | 502, « Modèle introuvable sur le serveur Ollama : ... » | le run s'arrête, même message |
| serveur arrêté | 503, « Serveur Ollama injoignable (réseau IUT requis) » | non testé |

Aucune panne ne fait planter l'application, et chaque message nomme la
cause. Le délai dépassé (504) n'a pas été montré en direct : il est couvert
par les tests automatiques. Le message d'erreur du faux serveur a été écrit
par nous, au format d'Ollama.

## 10. Métriques d'inférence (15/12/2026)

Sortie : `essai-12-metriques-inference.md`. 4 images retirées de l'index
puis réindexées par le bouton, avec la sortie structurée.

| Image | Durée | Tokens générés | Tokens/s |
|---|---|---|---|
| `bench_2.jpg` | 32,5 s | 176 | 22,8 |
| `bicycle_0.jpg` | 37,8 s | 323 | 22,7 |
| `car_0.jpg` | 49,6 s | 556 | 22,3 |
| `beach_1.jpg` | 57,2 s | 716 | 22,1 |
| **Moyenne** | **44,3 s** | **443** | **22,5** |

La vitesse de génération est stable : une image prend environ **24 s fixes
+ tokens ÷ 22,5**. `beach_1.jpg`, en échec au §8, s'indexe maintenant : la
sortie structurée (PR #40) est l'explication la plus probable. Recherche :
1,84 s pour la première après le démarrage du backend, 0,12 s ensuite
(en-tête `Server-Timing`).

## 11. Paramètres des modèles (15/12/2026)

Sortie : `essai-13-parametres-ollama.md`. Lecture de `/api/show` et
`/api/ps` sur le serveur de l'IUT (Ollama 0.33.3).

| Mesure | Valeur |
|---|---|
| Dimension des embeddings | 768 |
| Fenêtre de contexte du VLM réellement chargée | 4 096 tokens (le modèle en accepte 262 144) |
| Fenêtre de l'embedding | 2 048 tokens |
| Prompt d'indexation (image + consignes + schéma) | 1 600 tokens |
| `think: true` | refusé, HTTP 400 « does not support thinking » |
| Même appel au VLM, relancé quelques minutes après | 44,7 s, puis 8,3 s |

Il reste environ 2 500 tokens pour la réponse, alors qu'une réponse normale
en fait 176 à 716 : la boucle de `beach_1.jpg` au §8 a très probablement
rempli la fenêtre. D'où la détection d'une réponse coupée
(`done_reason: "length"`). Les 24 s fixes du §10 correspondent au
traitement du prompt, image comprise : Ollama le garde en cache, d'où les
8,3 s à la relance. Les deux modèles tournent sans GPU (`size_vram: 0`).

Limite de génération, vérifiée le même jour sur `bench_2.jpg` : avec
`num_predict: 50`, la réponse s'arrête à 50 tokens et l'image est mise en
échec ; avec `num_predict: 1500` (valeur retenue), la réponse normale de 178
tokens passe sans changement.

## 12. Requêtes valides et absurdes : peut-on fixer un seuil ? (15/12/2026)

Sortie : `essai-16-seuil-similarite.md`. Script :
`scripts/manual_similarity_threshold.py`, 103 requêtes envoyées à l'API
(`k = 5`) sur l'index complet des 30 images.

Une recherche renvoie toujours k images, même pour « azerty qsdf » : ChromaDB
cherche les plus proches voisins, il n'a pas de notion de « rien de
pertinent ». La mesure regarde si le meilleur score permet de reconnaître
une requête sans réponse.

| Groupe | n | Médiane du meilleur score | Min - max |
|---|---|---|---|
| valides (sujet, détail, décor, couleur, synonyme) | 55 | 0,666 | 0,493 - 0,988 |
| charabia | 12 | 0,489 | 0,395 - 0,577 |
| hors sujet | 12 | 0,431 | 0,345 - 0,516 |
| objet réel absent (« une girafe ») | 14 | 0,524 | 0,442 - 0,664 |
| très court (« a », « ok ») | 10 | 0,565 | 0,386 - 0,623 |

| Règle | Valides gardées | Non valides rejetées |
|---|---|---|
| meilleur score ≥ 0,60 | 84 % | 96 % |
| écart n° 1 / n° 5 ≥ 0,09 | 82 % | 94 % |
| les deux | 80 % | 100 % |

Un seuil à 0,60 écarte presque tout l'absurde, au prix d'environ une
requête valide sur six ; c'est aussi à peu près le 95e percentile des
requêtes absurdes (0,593). Il est appliqué depuis (`VCROP_MIN_SIMILARITY`) :
une requête dont même l'élément le plus proche est sous 0,60 ne renvoie
aucune image. Les cas difficiles sont les objets absents qui
partagent un mot avec un texte indexé (« un chat **noir** » → « fenêtre
**noir** », 0,664) et les requêtes très courtes. Sur ces 55 requêtes
valides, l'image attendue est au rang 1 dans 67 % des cas et dans le top 5
dans 85 % ; les détails secondaires sont les moins bien trouvés (3 sur 11 au
rang 1), parce que le VLM ne les décrit pas toujours.

## Limites de ces mesures

- **Petit échantillon** : 10 requêtes, écrites par la même personne qui a
  conçu le système. Le 9 sur 10 donne une tendance, pas une performance
  garantie.
- **Faux positifs récurrents** : sur les 10 requêtes, `workbench_1` apparaît
  6 fois dans les résultats et `desktop_0` 4 fois. Ces images contiennent
  beaucoup de petits objets, donc souvent un élément vaguement proche.
- **Seuil imparfait** : le seuil de 0,60 (§12) rejette 96 % des requêtes
  absurdes, mais aussi environ 16 % des requêtes valides, et il a été
  choisi sur les mêmes requêtes que celles qui le mesurent. Les chiffres du
  §3 (distances de 0,36 à 0,95) portaient sur 10 requêtes valides
  seulement.
- **Synonymes** : la recherche dépend des mots choisis par le VLM.
- **Facteur 10 non vérifié** : le nombre d'éléments demandés à ChromaDB
  (`k × 10`) n'a pas été confronté au nombre réel de doublons d'image.
- **Évaluation non relancée** : le 9 sur 10 a été mesuré avant le bonus de
  label (0,1, valeur arbitraire) et avant la température 0. Leur effet sur
  ce score n'a pas été mesuré.
- **Métriques sur 4 images seulement** : les 22,5 tokens/s et les 24 s
  fixes du §10 sont à confirmer sur un run complet des 30 images.
- **Serveur partagé** : les durées dépendent de la charge du serveur de
  l'IUT et du cache d'Ollama (§11) ; deux runs ne sont comparables qu'à
  charge égale.

## Pistes non testées

- Ajouter le préfixe de tâche recommandé pour `embeddinggemma` côté requête
  (à vérifier dans la fiche du modèle).
- Comparer des variantes du texte indexé, par exemple avec et sans l'état.
- Une reformulation de la requête par un LLM avant l'embedding, pour les
  synonymes (hors périmètre actuel).
- Valider la limite de génération du VLM (`num_predict: 1500`, en place
  depuis le 15/12/2026) sur un run complet des 30 images : aucune réponse
  correcte ne doit être coupée.
- Relancer `scripts/manual_eval_search.py` avec et sans le bonus de label
  (`VCROP_LABEL_BONUS=0`) pour mesurer son effet.
- Valider le seuil du §12 sur des requêtes écrites par d'autres personnes,
  et ajouter une longueur minimale de requête pour les requêtes très
  courtes (« a », « ok »), qui passent le seuil plus facilement que le
  charabia.
