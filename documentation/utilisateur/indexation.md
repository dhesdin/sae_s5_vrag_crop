# 3. Préparer les images (indexation)

Avant de pouvoir chercher dans vos photos, l'application doit les
**regarder une première fois**. C'est ce qu'on appelle l'**indexation**.

## Ce qui se passe pendant l'indexation

Pour chaque photo, l'intelligence artificielle de l'IUT écrit ce qu'elle
voit : le sujet principal, le décor, et chaque objet avec sa couleur.
L'application range ces descriptions dans un **index**, un peu comme le
fichier d'une bibliothèque, pour pouvoir les comparer très vite ensuite.

```mermaid
flowchart LR
    A["Photo"] --> B["L'IA décrit la photo<br/>(1 à 2 minutes)"]
    B --> C["Chaque élément est<br/>rendu comparable"]
    C --> D[("Index")]
    D --> E{"Encore des<br/>photos ?"}
    E -->|oui| A
    E -->|non| F["Indexation terminée"]
```

!!! info "Une seule fois par photo"
    Une photo déjà indexée n'est jamais refaite. Si vous ajoutez des
    photos plus tard, seules les nouvelles seront traitées.

## Quand faut-il indexer ?

- **après l'installation**, avant la toute première recherche : l'index
  n'existe pas encore ;
- **après avoir ajouté des photos** dans le dossier `dataset` ;
- quand une recherche affiche « Index de recherche absent ».

Dans les autres cas, inutile de recommencer : l'index est conservé, même
quand vous éteignez l'application.

## Étape par étape

### 1. Vérifier les photos à indexer

Les photos à indexer sont celles du dossier **`dataset`**, dans le dossier
de l'application. Il contient déjà 30 photos d'exemple.

Pour utiliser vos propres photos, copiez-les dans ce dossier. Formats
acceptés : **`.jpg`, `.jpeg` et `.png`**. Les autres fichiers sont ignorés.

!!! warning "Deux photos, deux noms"
    Une photo est reconnue par son **nom de fichier**. Si vous ajoutez une
    photo qui porte le même nom qu'une photo déjà indexée, elle est
    considérée comme déjà faite et ne sera pas décrite. Renommez-la avant.

### 2. Cliquer sur « Indexer »

Le bouton **Indexer** se trouve en haut à droite de l'écran (repère 3 sur
la page [Découvrir l'écran](interface.md)).

### 3. Suivre la progression

Le bouton devient gris et affiche **Indexation…**. À sa gauche, un compteur
indique le nombre de photos traitées sur le total, et une barre de
progression avance sous le bouton.

![Indexation en cours : 12 photos traitées sur 30](../images/06-indexation-en-cours.png){ .capture }

!!! tip "Combien de temps ?"
    Comptez **une à deux minutes par photo**. Lors du dernier essai
    (09/12/2026, à l'IUT), les 30 photos d'exemple ont pris **environ une
    heure**. La durée dépend aussi de la charge du serveur de l'IUT, qui
    est partagé.

Pendant ce temps :

- **vous pouvez faire des recherches** : l'application reste utilisable,
  sur les photos déjà indexées ;
- **vous pouvez recharger la page** : la progression réapparaît ;
- **l'application doit rester allumée** : si vous l'arrêtez, l'indexation
  s'arrête aussi. Ce n'est pas grave : cliquez de nouveau sur **Indexer**
  au prochain lancement, elle reprendra là où elle s'était arrêtée.

### 4. Lire le bilan

À la fin, un message apparaît en haut à droite pendant quelques secondes
(la croix le ferme tout de suite). Celui-ci reprend le bilan réel du
dernier essai : 29 photos indexées, une en échec.

![Message de fin d'indexation](../images/07-indexation-terminee.png){ .capture }

| Partie du message | Ce que ça veut dire |
|---|---|
| « N images indexées » | photos décrites et ajoutées à l'index cette fois-ci |
| « N déjà présentes » | photos déjà indexées avant, laissées telles quelles |
| « N en échec » | photos que l'IA n'a pas réussi à décrire (voir plus bas) |

Les parties à zéro ne sont pas affichées.

## Si une photo est « en échec »

Il arrive que l'IA ne parvienne pas à décrire une photo : sa réponse est
incomplète ou illisible. La photo est alors mise de côté et l'indexation
continue avec les suivantes. Les autres photos sont cherchables
normalement.

Relancer l'indexation **ne règle généralement pas** le problème : l'IA est
réglée pour répondre la même chose à chaque fois pour une même photo. Lors
du dernier essai, la photo en échec a échoué de la même façon à la
relance. Elle ne sera simplement pas trouvée par la recherche.

## Si l'indexation s'interrompt

Un message **Indexation interrompue** signifie que l'indexation s'est
arrêtée en cours de route, par exemple parce que le serveur de l'IUT n'est
plus joignable. Le message en donne la raison.

Les photos déjà traitées restent dans l'index. Une fois le problème réglé
(voir [Que faire si…](faq.md)), cliquez de nouveau sur **Indexer** : seules
les photos manquantes seront traitées.

Étape suivante : [Rechercher une image](recherche.md).
