# Essai 16 : scores des requêtes valides et absurdes, peut-on fixer un seuil ?

**Date :** 15/12/2026, à l'IUT
**Question :** une recherche renvoie toujours k images, même pour « n'importe quoi » (recherche des plus proches voisins). Le score de similarité permet-il de reconnaître une requête sans réponse dans le dataset ?
**Méthode :** `scripts/manual_similarity_threshold.py` envoie les 103 requêtes de `scripts/similarity_queries.json` à l'API (`POST /requests/`, `k = 5`, le même chemin que l'interface) et relève pour chacune le meilleur score (`similarity`), le 5e, et si l'image attendue est trouvée.
**Configuration :** index complet du jour (30 images sur 30, 0 échec, température 0, sortie structurée, `num_predict: 1500`), `embeddinggemma:latest`, bonus de label 0,1. Durée : 10 s pour les 103 requêtes.

## Requêtes

| Groupe | Catégorie | n | Exemple |
| --- | --- | --- | --- |
| valides | sujet principal | 11 | « un parasol au-dessus de deux transats » |
| valides | détail secondaire | 11 | « une bouée gonflable verte » |
| valides | décor | 11 | « une eau turquoise avec des îlots rocheux » |
| valides | couleur + objet | 11 | « un vélo bleu » |
| valides | synonyme ou paraphrase | 11 | « un sofa », « une bicyclette » |
| non valides | charabia | 12 | « azerty qsdf » |
| non valides | hors sujet | 12 | « facture EDF », « la démocratie » |
| non valides | objet réel absent | 14 | « une girafe », « un chat noir » |
| non valides | très court ou bizarre | 10 | « a », « ok », « ... », « 😀 » |

Les requêtes valides ont été écrites à partir de `dataset/ground_truth.json` (contenu attendu de chaque image), avec leurs images attendues, sans regarder les textes de l'index. Pour les objets absents, aucun des 14 mots n'apparaît dans les 251 textes de l'index (vérifié dans `chroma.sqlite3`, en lecture seule).

## Meilleur score par catégorie

| Catégorie | n | min | Q1 | médiane | moyenne | Q3 | max |
| --- | --- | --- | --- | --- | --- | --- | --- |
| sujet principal | 11 | 0,537 | 0,676 | 0,704 | 0,744 | 0,802 | 0,988 |
| détail secondaire | 11 | 0,511 | 0,576 | 0,613 | 0,637 | 0,687 | 0,808 |
| décor | 11 | 0,493 | 0,632 | 0,653 | 0,656 | 0,710 | 0,755 |
| couleur + objet | 11 | 0,553 | 0,706 | 0,763 | 0,747 | 0,801 | 0,907 |
| synonyme ou paraphrase | 11 | 0,510 | 0,621 | 0,637 | 0,639 | 0,661 | 0,775 |
| charabia | 12 | 0,395 | 0,466 | 0,489 | 0,486 | 0,512 | 0,577 |
| hors sujet | 12 | 0,345 | 0,405 | 0,431 | 0,435 | 0,467 | 0,516 |
| objet réel absent | 14 | 0,442 | 0,488 | 0,524 | 0,532 | 0,566 | 0,664 |
| très court ou bizarre | 10 | 0,386 | 0,519 | 0,565 | 0,535 | 0,582 | 0,623 |
| **toutes valides** | **55** | 0,493 | 0,621 | **0,666** | 0,685 | 0,757 | 0,988 |
| **toutes non valides** | **48** | 0,345 | 0,444 | **0,491** | 0,497 | 0,549 | 0,664 |

Écart entre le n° 1 et le n° 5 (est-ce qu'une image se détache ?) :

| Groupe | min | Q1 | médiane | Q3 | max |
| --- | --- | --- | --- | --- | --- |
| valides | 0,027 | 0,112 | **0,151** | 0,221 | 0,447 |
| non valides | 0,012 | 0,025 | **0,037** | 0,054 | 0,112 |

## Percentiles

Pour les requêtes valides, ce sont les percentiles **bas** qui comptent (au-dessus de quel score se trouvent 90 % ou 95 % des bonnes requêtes ?). Pour les requêtes absurdes, ce sont les percentiles **hauts** (en dessous de quel score se trouvent 90 % ou 95 % de l'absurde ?).

Meilleur score :

| Groupe | n | P5 | P10 | P50 | P90 | P95 |
| --- | --- | --- | --- | --- | --- | --- |
| **valides** | 55 | **0,524** | **0,554** | 0,666 | 0,812 | 0,851 |
| **non valides** | 48 | 0,398 | 0,404 | 0,491 | **0,580** | **0,593** |
| charabia | 12 | 0,422 | 0,444 | 0,489 | 0,518 | 0,545 |
| hors sujet | 12 | 0,376 | 0,402 | 0,431 | 0,480 | 0,496 |
| objet réel absent | 14 | 0,469 | 0,484 | 0,524 | 0,586 | 0,615 |
| très court ou bizarre | 10 | 0,394 | 0,402 | 0,565 | 0,598 | 0,611 |

Écart entre le n° 1 et le n° 5 :

| Groupe | P5 | P10 | P50 | P90 | P95 |
| --- | --- | --- | --- | --- | --- |
| valides | 0,049 | **0,057** | 0,151 | 0,281 | 0,323 |
| non valides | 0,013 | 0,015 | 0,037 | 0,074 | **0,097** |

Les deux percentiles ne se rejoignent pas : le P95 de l'absurde (0,593) est plus haut que le P10 des valides (0,554). Entre les deux, tout seuil fait une erreur d'un côté ou de l'autre :

| Seuil | Logique | Valides gardées | Non valides rejetées |
| --- | --- | --- | --- |
| 0,554 (P10 des valides) | perdre au plus 10 % des bonnes requêtes | 49/55 (89 %) | 36/48 (75 %) |
| 0,58 (P90 de l'absurde) | laisser passer au plus 10 % de l'absurde | 47/55 (85 %) | 43/48 (90 %) |
| **0,60** (≈ P95 de l'absurde) | laisser passer au plus 5 % de l'absurde | 46/55 (84 %) | 46/48 (96 %) |

Avec 48 valeurs, le P95 repose sur 2 ou 3 requêtes : une seule requête de plus comme « un chat noir » le déplacerait. Par catégorie (10 à 14 requêtes), le P95 est presque le maximum.

## Image attendue trouvée (requêtes valides)

| Catégorie | rang 1 | top 5 |
| --- | --- | --- |
| sujet principal | 9/11 | 11/11 |
| détail secondaire | 3/11 | 5/11 |
| décor | 8/11 | 10/11 |
| couleur + objet | 8/11 | 10/11 |
| synonyme ou paraphrase | 9/11 | 11/11 |
| **toutes** | **37/55 (67 %)** | **47/55 (85 %)** |

## Seuils

Une requête est « gardée » si son meilleur score est au moins égal au seuil. J de Youden = part des valides gardées + part des non valides rejetées − 1 (1 = séparation parfaite, 0 = pas mieux que le hasard).

| Seuil sur le meilleur score | Valides gardées | Non valides rejetées | J |
| --- | --- | --- | --- |
| 0,50 | 98 % | 54 % | 0,52 |
| 0,52 | 95 % | 69 % | 0,63 |
| 0,56 | 87 % | 77 % | 0,64 |
| 0,58 | 85 % | 90 % | 0,75 |
| **0,60** | **84 %** | **96 %** | **0,79** |
| 0,62 | 78 % | 96 % | 0,74 |
| 0,64 | 67 % | 98 % | 0,65 |
| 0,68 | 45 % | 100 % | 0,45 |

| Règle | Valides gardées | Non valides rejetées | J |
| --- | --- | --- | --- |
| écart n° 1 / n° 5 ≥ 0,09 | 82 % | 94 % | 0,76 |
| meilleur score ≥ 0,59 **et** écart ≥ 0,09 | 80 % | 100 % | 0,80 |

Le tableau complet (seuils de 0,40 à 0,80) est affiché par le script.

## Cas limites

Requêtes non valides au-dessus de 0,58 :

| Score | Requête | Image n° 1 : texte trouvé |
| --- | --- | --- |
| 0,664 | un chat noir | `bicycle_0` : « fenêtre noir » |
| 0,623 | a | `bench_0` : « tronc d'arbre » |
| 0,595 | ok | `bench_0` : « tronc d'arbre » |
| 0,589 | une guitare électrique | `workbench_2` : « une perceuse électrique noire et orange » |
| 0,584 | ... | `bench_0` : « tronc d'arbre » |
| 0,579 | la tour Eiffel | `beach_1` : « maison de plage » |

Requêtes valides sous 0,60 (coupées par ce seuil) : 9 sur 55, dont 3 dont l'image attendue n'était de toute façon pas dans le top 5 (« un pied à coulisse », « un gobelet turquoise », « un miroir sur pied »). Parmi les 47 requêtes valides bien trouvées, le seuil 0,60 en garde 41 (87 %).

## Constats

1. **Les deux groupes se séparent** : médiane 0,666 pour les requêtes valides, 0,491 pour les non valides. Ils se chevauchent entre 0,49 et 0,66 environ.
2. **Un seuil fixe à 0,60 est le meilleur compromis mesuré** : 96 % des requêtes absurdes rejetées, 84 % des valides gardées. Au-dessus, on perd vite des bonnes réponses (45 % gardées à 0,68) ; en dessous, l'absurde passe (54 % seulement rejeté à 0,50). Les deux méthodes, Youden et le 95e percentile de l'absurde, donnent la même valeur.
3. **L'écart entre le n° 1 et le n° 5 marche presque aussi bien** (0,09 : 82 % / 94 %). Une requête absurde donne des scores « plats » (écart médian 0,037), une bonne requête fait ressortir une image (0,151). Combiné au score (≥ 0,59 et écart ≥ 0,09), aucune requête non valide de l'essai ne passe, pour 80 % des valides gardées.
4. **Les objets réels absents sont les plus difficiles**, comme prévu : médiane 0,524, jusqu'à 0,664. Le score vient d'un mot partagé avec un texte indexé : la couleur (« chat **noir** » → « fenêtre **noir** ») ou un adjectif (« guitare **électrique** » → « perceuse **électrique** »). L'embedding compare des mots et des tournures, pas des objets.
5. **Les requêtes très courtes ont des scores plus hauts que le charabia** (médiane 0,565 contre 0,489) : « a », « ok » et « ... » tombent tous sur « tronc d'arbre », un des textes les plus courts de l'index. Une longueur minimale de requête les écarterait plus sûrement qu'un seuil.
6. **Les détails secondaires sont mal trouvés** (3/11 au rang 1, 5/11 dans le top 5), indépendamment du seuil. Exemple : « un bol de myrtilles » renvoie « fraises rouge dans un bol » (`kitchen_2`). Ce n'est pas la recherche qui échoue, c'est la description : le VLM ne cite pas tous les petits objets, ou les nomme autrement.
7. **Évaluation sur 55 requêtes** : 67 % des images attendues au rang 1, 85 % dans le top 5. C'est plus bas que le 9 sur 10 de l'essai 4 (top 3, 10 requêtes), et plus représentatif, car les détails secondaires et les synonymes sont maintenant comptés.

## Limites

- **Une seule personne a écrit les requêtes**, en connaissant le système : elles sont moins variées que celles de vrais utilisateurs.
- **Taille d'échantillon** : avec 48 et 55 requêtes, les pourcentages ont une marge d'erreur de l'ordre de ±5 à ±10 points (par exemple, 96 % de rejet correspond environ à un intervalle de 86 à 99 %).
- **Seuil propre à ce modèle et à cet index** : les scores dépendent de l'échelle d'`embeddinggemma` et des textes écrits par le VLM. Un changement de modèle d'embedding, de prompt ou de température oblige à refaire la mesure.
- **Seuil choisi sur les mêmes requêtes que celles qui le mesurent** : un nouveau jeu de requêtes donnerait des pourcentages un peu moins bons.
- Mesure faite avec le bonus de label (0,1) : il change le classement, pas les scores renvoyés, donc pas les statistiques du meilleur score.

## Suite : seuil appliqué (branche `feature/similarity-threshold`)

Le seuil est appliqué dans le code : `VCROP_MIN_SIMILARITY=0.6`. Si même l'élément le plus proche de l'index est sous 0,6, `search_image` renvoie une liste vide, et l'interface affiche « Aucune image trouvée ». Le seuil porte sur la requête entière, avec la similarité brute (sans le bonus de label).

Vérification du nouveau code sur les mêmes 103 requêtes, vrai embedding de l'IUT, copie de l'index :

| Résultat | Valeur |
| --- | --- |
| requêtes valides qui renvoient des images | 46/55 (84 %) |
| requêtes absurdes sans résultat | 46/48 (96 %) |
| requêtes absurdes qui passent encore | « un chat noir », « a » |
| « un vélo bleu » | 5 images, `bicycle_1.jpg` en premier |
| « azerty qsdf », « une girafe » | aucune image |

Les chiffres sont ceux de la mesure : l'embedding est déterministe, une même requête donne le même score.

## Relancer la mesure

Le script mesure les scores bruts : le backend doit tourner sans seuil, sinon les requêtes absurdes ne renvoient plus rien (le script s'arrête avec un message).

```bash
VCROP_MIN_SIMILARITY=-1 docker compose up -d            # API sur localhost:8000, index complet, sans seuil
python scripts/manual_similarity_threshold.py --out resultats.json
docker compose up -d                                    # retour au seuil du .env
```
