# 4. Rechercher une image

Une fois les photos [préparées](indexation.md), vous pouvez chercher dedans
en décrivant ce que vous voulez voir.

## Étape par étape

### 1. Écrire votre description

Cliquez dans la zone de recherche, au centre de l'écran, et décrivez la
photo que vous cherchez, en français, comme vous le diriez à quelqu'un.

![Description saisie dans la zone de recherche](../images/02-saisie.png){ .capture }

### 2. Lancer la recherche

Cliquez sur **Rechercher**, ou appuyez sur ++enter++.

Une fenêtre s'ouvre avec votre demande à droite et le message
**Recherche en cours...** pendant que l'application cherche.

![Recherche en cours](../images/03-recherche-en-cours.png){ .capture }

La réponse arrive en général en moins d'une seconde. La première recherche
après le lancement peut prendre un peu plus longtemps, le temps que le
serveur de l'IUT se prépare.

### 3. Regarder les résultats

L'application affiche les **5 photos** qui correspondent le mieux, de la
plus proche à la moins proche.

![Les 5 photos trouvées pour « un vélo garé contre un mur »](../images/04-resultats.png){ .capture }

Sous la liste, en petit, l'application indique le temps qu'a pris la
recherche, par exemple **Recherche en 0.27 s**. C'est une simple
information : vous n'avez rien à en faire. Lors des essais à l'IUT, une
recherche prenait entre 0,1 et 0,4 s ; la première après le lancement,
environ 2 s.

![Temps de recherche affiché sous les résultats](../images/recherche-temps.png){ .capture width="560" }

Pour savoir comment lire le rang, le score et le texte de chaque photo,
voir [Lire les résultats](resultats.md).

### 4. Chercher autre chose

Écrivez une nouvelle description dans la zone en bas de la fenêtre et
lancez-la. Les recherches s'empilent comme dans une conversation, la plus
récente en bas. Pour revenir à l'accueil, cliquez sur la croix en haut à
droite de la fenêtre.

## Bien écrire sa recherche

L'IA a décrit chaque photo avec des phrases courtes, comme « ananas jaune
dans un bac » ou « un vélo noir appuyé contre un mur ». Plus votre recherche
leur ressemble, meilleur est le résultat.

| Conseil | À éviter | Plutôt |
|---|---|---|
| Nommez l'objet et sa **couleur** | un lampadaire | un lampadaire noir |
| Restez **court et concret** | une photo qui me rappelle les vacances | un parasol sur une plage |
| Utilisez le **mot courant** pour l'objet | un deux-roues | un vélo, une moto |
| Écrivez le mot **au singulier** | des vélos | un vélo |
| Si ça ne marche pas, essayez un **synonyme** | un scooter | une moto |

Les exemples « lampadaire » et « scooter » viennent des essais du projet :
« un lampadaire » ne trouvait pas la bonne photo, « un lampadaire noir » la
plaçait en première position ; « un scooter » ne trouvait qu'une des deux
photos attendues, car l'IA avait écrit « moto ».

!!! warning "100 caractères maximum"
    Seuls les 100 premiers caractères de votre recherche sont pris en
    compte. Au-delà, la fin est ignorée sans prévenir.

!!! note "Une recherche vide ne fait rien"
    Si la zone est vide, ou ne contient que des espaces, rien ne se passe.

## Ce que la recherche sait faire, et ce qu'elle ne sait pas faire

| Elle sait | Elle ne sait pas |
|---|---|
| retrouver une photo par un **objet**, même petit | retrouver une photo par sa **date** ou son **nom de fichier** |
| tenir compte des **couleurs** et du **décor** | chercher à partir d'une **photo** : la recherche se fait uniquement avec du texte |
| comprendre des phrases au **sens proche** (« garé », « appuyé ») | trouver une photo qui n'a pas été [indexée](indexation.md) |
| chercher pendant une indexation en cours | dire « aucune photo ne correspond » : elle montre toujours les plus proches |

Le dernier point est important : l'application affiche **toujours** les
photos les plus proches, même si aucune ne correspond vraiment. C'est à vous
de juger, avec le score et le texte trouvé (voir
[Lire les résultats](resultats.md)).

Étape suivante : [Lire les résultats](resultats.md).
