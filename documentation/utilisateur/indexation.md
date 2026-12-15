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
    A["Photo"] --> B["L'IA décrit la photo<br/>(environ 1 minute)"]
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

Sous la barre, une petite ligne donne des nouvelles de la **dernière photo
terminée** : son nom, le temps que l'IA a mis à la décrire, et la vitesse
à laquelle elle a écrit sa description, en *tokens* par seconde (un token
est un petit morceau de mot, voir le [glossaire](glossaire.md)). Par
exemple : « car_2.jpg : 51.1 s · 22.7 tokens/s ». C'est une simple
information : vous n'avez rien à en faire.

![Indexation en cours : 12 photos traitées sur 30](../images/06-indexation-en-cours.png){ .capture }

!!! tip "Combien de temps ?"
    Comptez **environ une minute par photo**. Lors du dernier essai
    (15/12/2026, à l'IUT), les 30 photos d'exemple ont pris **environ
    32 minutes**, soit 55 secondes par photo en moyenne. La durée dépend aussi de la
    charge du serveur de l'IUT, qui est partagé : un essai précédent, le
    09/12/2026, avait pris environ une heure.

Pendant ce temps :

- **vous pouvez faire des recherches** : l'application reste utilisable,
  sur les photos déjà indexées ;
- **vous pouvez recharger la page** : la progression réapparaît ;
- **l'application doit rester allumée** : si vous l'arrêtez, l'indexation
  s'arrête aussi. Ce n'est pas grave : cliquez de nouveau sur **Indexer**
  au prochain lancement, elle reprendra là où elle s'était arrêtée.

### 4. Lire le bilan

À la fin, un message apparaît en haut à droite pendant 10 secondes
(la croix le ferme tout de suite). Celui-ci est le bilan réel du
dernier essai : 27 photos indexées, 3 en échec, 55,1 secondes par photo
en moyenne, à 22,4 tokens par seconde.

![Message de fin d'indexation](../images/07-indexation-terminee.png){ .capture }

| Partie du message | Ce que ça veut dire |
|---|---|
| « N images indexées » | photos décrites et ajoutées à l'index cette fois-ci |
| « N déjà présentes » | photos déjà indexées avant, laissées telles quelles |
| « N en échec » | photos que l'IA n'a pas réussi à décrire (voir plus bas) |
| « moyenne … par image » | temps moyen mis par l'IA pour décrire une photo, et sa vitesse d'écriture moyenne, calculés sur les photos décrites cette fois-ci |

Les parties à zéro ne sont pas affichées. La moyenne n'apparaît pas si
aucune photo n'a été décrite (par exemple quand elles étaient toutes déjà
présentes).

## Si une photo est « en échec »

Il arrive que l'IA ne parvienne pas à décrire une photo. La photo est
alors mise de côté et l'indexation continue avec les suivantes. Les autres
photos sont cherchables normalement. Les raisons possibles :

- la réponse de l'IA est incomplète ou illisible ;
- l'IA s'est mise à tourner en rond et sa description devenait beaucoup
  trop longue : l'application l'arrête au lieu d'attendre plusieurs
  minutes pour rien ;
- le serveur de l'IUT a mis trop de temps à répondre (plus de 5 minutes
  pour une photo) ;
- le serveur de l'IUT a répondu par une erreur pour cette photo, par
  exemple parce qu'il manquait de mémoire à ce moment-là.

**Une relance peut maintenant réussir** : cliquez de nouveau sur
**Indexer**, seules les photos en échec sont reprises. Une panne du
serveur (temps dépassé, erreur) est souvent passagère, et l'IA ne tourne
pas forcément en rond deux fois sur la même photo. Lors du dernier essai
(15/12/2026), 3 photos étaient en échec car leur description devenait
trop longue ; à la relance, **les 3 ont été décrites normalement**, en
une minute environ chacune.

Si la même photo échoue encore après deux ou trois relances, inutile
d'insister : elle ne sera simplement pas trouvée par la recherche.

## Si l'indexation s'interrompt

Un message **Indexation interrompue** signifie que l'indexation s'est
arrêtée en cours de route, par exemple parce que le serveur de l'IUT n'est
plus joignable. Le message en donne la raison.

Les photos déjà traitées restent dans l'index. Une fois le problème réglé
(voir [Que faire si…](faq.md#pendant-lindexation)), cliquez de nouveau sur
**Indexer** : seules les photos manquantes seront traitées.

![Indexation interrompue : modèle introuvable](../images/erreur-modele-indexation.png){ .capture width="400" }

Un cas à part : **« Modèle introuvable sur le serveur Ollama »**. Le
programme d'IA qui décrit les photos n'est pas installé sur le serveur, ou
son nom est mal écrit dans la configuration. Toutes les photos
échoueraient de la même façon, alors l'indexation s'arrête tout de suite.
Ici, **réessayer ne sert à rien** : l'erreur ne disparaîtra pas toute
seule. Transmettez le message à la personne qui a installé l'application
(voir [Que faire si…](faq.md#pendant-lindexation)).

Étape suivante : [Rechercher une image](recherche.md).
