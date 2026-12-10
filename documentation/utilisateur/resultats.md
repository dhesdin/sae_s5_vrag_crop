# 5. Lire les résultats

Pour chaque recherche, l'application affiche les 5 photos les plus proches
de votre description. Chaque ligne donne quatre informations.

![Résultats pour « un vélo garé contre un mur »](../images/resultats-liste.png){ .capture }

## Les quatre informations d'une ligne

### Le rang : `#1`, `#2`…

La place de la photo dans le classement. `#1` est la photo qui correspond le
mieux à votre description, `#5` la moins bonne des cinq.

### La vignette

Un aperçu de la photo. Pour la voir en grand, faites un clic droit sur la
vignette, puis **Ouvrir l'image dans un nouvel onglet**.

### Le score

Un nombre qui indique **à quel point la photo ressemble à votre
description**. Plus il est grand, plus la ressemblance est forte.

Le score va en pratique de 0 à 1. Sur les essais du projet, les bonnes
photos avaient le plus souvent un score entre 0,65 et 0,82, et les photos
hors sujet entre 0,48 et 0,60 : ce sont des repères, pas des règles.

Dans l'exemple ci-dessus, les 4 premières photos montrent bien un vélo
contre un mur (scores de 0,80 à 0,82), alors que la 5e (0,60) montre une rue
où le vélo n'est qu'un détail.

!!! warning "Le score est un indice, pas une note"
    Il n'existe pas de valeur au-dessus de laquelle une photo est
    forcément la bonne. Les essais du projet n'ont pas trouvé de seuil
    fiable. Fiez-vous surtout à **l'ordre** des photos et au **texte
    trouvé**.

### Le texte trouvé

La phrase écrite par l'IA, lors de la [préparation](indexation.md), sur
l'élément de la photo qui ressemble le plus à votre description. C'est
l'**explication** du résultat : elle vous dit pourquoi la photo a été
choisie.

Ce texte peut parler du sujet principal de la photo, de son décor, ou d'un
simple objet au second plan. C'est ce qui permet de retrouver une photo par
un détail.

## Pourquoi une photo sans rapport apparaît-elle ?

L'application montre **toujours** 5 photos, même s'il n'y en a pas 5 qui
correspondent. Les dernières places peuvent donc être occupées par des
photos qui n'ont qu'un petit point commun avec votre description.

Lisez alors le texte trouvé. Par exemple, lors d'un essai, la recherche
« un vélo bleu » a fait remonter en 2e position une photo d'atelier, dont
le texte trouvé était « moules bleu » : la couleur correspondait, pas
l'objet.

```mermaid
flowchart TD
    A["Une photo apparaît"] --> B{"Le texte trouvé<br/>correspond-il à<br/>ma description ?"}
    B -->|oui| C["Bon résultat"]
    B -->|non| D{"Le score est-il<br/>nettement plus bas<br/>que celui du #1 ?"}
    D -->|oui| E["Résultat de remplissage :<br/>vous pouvez l'ignorer"]
    D -->|non| F["Reformulez votre recherche<br/>(voir les conseils)"]
```

Quelques photos très chargées en objets (un établi, un bureau) reviennent
souvent dans les résultats, même sans rapport : elles ont beaucoup de
petits objets, donc souvent un élément « assez proche ». C'est une limite
connue de l'application.

## La photo que je cherche n'apparaît pas

1. **Reformulez** en suivant les [conseils de recherche](recherche.md#bien-ecrire-sa-recherche) :
   ajoutez la couleur, essayez un synonyme.
2. **Vérifiez que la photo a été préparée** : elle doit être dans le
   dossier `dataset` et l'indexation doit être passée depuis qu'elle y a
   été ajoutée.
3. **Elle est peut-être « en échec »** : si le bilan de l'indexation
   signalait des photos en échec, la vôtre en fait peut-être partie (voir
   [Préparer les images](indexation.md#si-une-photo-est-en-echec)).

Étape suivante : [Arrêter et relancer](arreter.md).
