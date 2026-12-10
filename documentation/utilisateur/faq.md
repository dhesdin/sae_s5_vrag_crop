# Que faire si…

Cette page liste les problèmes que vous pouvez rencontrer, avec le message
exact affiché et la marche à suivre. Ils ont tous été rencontrés pendant le
projet.

## Pendant une recherche

Les erreurs de recherche s'affichent en rouge, à la place des résultats.

### « Serveur Ollama injoignable (réseau IUT requis) »

![Message « Serveur Ollama injoignable »](../images/erreur-ollama.png){ .capture width="560" }

**Ce que ça veut dire** : l'application n'arrive pas à joindre le serveur
d'intelligence artificielle de l'IUT (appelé *Ollama*).

**Que faire** :

1. Vérifiez que votre ordinateur est connecté au **réseau de l'IUT**. Le
   serveur n'est pas joignable depuis chez vous ni depuis un autre réseau.
2. Réessayez dans quelques instants : le serveur de l'IUT est partagé et
   peut être momentanément indisponible. Le même message s'affiche quand
   il répond par une erreur.
3. Si l'erreur persiste alors que vous êtes bien à l'IUT, la configuration
   de l'application est peut-être en cause : transmettez la page
   [Utilisation pour les développeurs](../technique/utilisation-developpeur.md#configuration)
   à la personne qui a installé l'application.

### « Index de recherche absent (lancer l'indexation) »

![Message « Index de recherche absent »](../images/erreur-index.png){ .capture width="560" }

**Ce que ça veut dire** : les photos n'ont pas encore été préparées.
C'est normal juste après l'installation.

**Que faire** : cliquez sur **Indexer** en haut à droite et suivez la page
[Préparer les images](indexation.md).

### « API injoignable (backend lancé ?) »

![Message « API injoignable »](../images/erreur-api.png){ .capture width="560" }

**Ce que ça veut dire** : la page s'affiche, mais le **moteur** de
l'application, qui fait les recherches, ne répond pas.

**Que faire** :

1. Vérifiez que l'application tourne : `docker compose ps` doit afficher
   `backend` avec `Up` (voir [Arrêter et relancer](arreter.md)). Sinon,
   relancez-la avec `docker compose up -d`.
2. Ouvrez l'application **sur l'ordinateur où elle est installée**, à
   l'adresse <http://localhost:8080>. Ouverte depuis un autre ordinateur,
   la page s'affiche mais ne trouve pas le moteur.

### « Requête invalide »

L'application n'a pas compris la recherche envoyée. Reformulez-la avec des
mots simples et relancez-la.

### Rien ne se passe quand je clique sur Rechercher

La zone de recherche est peut-être vide : une recherche vide est ignorée.
Une recherche est aussi ignorée tant que la précédente n'est pas terminée
(message « Recherche en cours... »).

### La photo que je cherche n'apparaît pas

Voir [Lire les résultats](resultats.md#la-photo-que-je-cherche-napparait-pas).

## Pendant l'indexation

Les messages d'indexation apparaissent en haut à droite de l'écran.

| Message | Ce que ça veut dire | Que faire |
|---|---|---|
| **Indexation interrompue**, suivi d'une raison | l'indexation s'est arrêtée en route, souvent parce que le serveur de l'IUT n'est plus joignable | réglez le problème (réseau de l'IUT), puis cliquez de nouveau sur **Indexer** : elle reprend où elle s'était arrêtée |
| **Indexation impossible** : « Dossier dataset absent » | le dossier des photos n'existe pas | vérifiez que le dossier `dataset` est bien dans le dossier de l'application, puis relancez l'application |
| **Indexation** : « API injoignable (backend lancé ?) » | le moteur ne répond plus | voir [API injoignable](#api-injoignable-backend-lance) ci-dessus |
| **Indexation terminée** avec « N en échec » | certaines photos n'ont pas pu être décrites | voir [Si une photo est en échec](indexation.md#si-une-photo-est-en-echec) |

### Le bouton Indexer reste gris

Une indexation est en cours, peut-être lancée depuis un autre onglet. Le
compteur à côté du bouton montre où elle en est. Attendez la fin.

### J'ai supprimé une photo du dossier, mais elle apparaît encore

Supprimer une photo du dossier `dataset` ne la retire pas de l'index : sa
description y reste, et elle peut encore apparaître dans les résultats,
sans aperçu. Pour repartir d'un index propre :

1. arrêtez l'application (`docker compose down`) ;
2. supprimez le dossier **`data/chroma`** dans le dossier de l'application
   (sous Linux, il peut falloir les droits administrateur) ;
3. relancez l'application (`docker compose up -d`) ;
4. cliquez sur **Indexer** : toutes les photos sont préparées de nouveau,
   ce qui prend du temps (environ une heure pour 30 photos).

## Au lancement

### La page <http://localhost:8080> ne s'affiche pas

L'application n'est pas lancée. Sous Windows et macOS, vérifiez que
**Docker Desktop** est ouvert, puis lancez `docker compose up -d` dans un
terminal ouvert dans le dossier de l'application (voir
[Arrêter et relancer](arreter.md)).

### Le terminal affiche « Cannot connect to the Docker daemon » ou « error during connect »

Docker n'est pas démarré. Ouvrez **Docker Desktop**, attendez qu'il soit
prêt, puis relancez la commande.

### Le terminal affiche « docker: command not found » ou « n'est pas reconnu »

Docker n'est pas installé, ou le terminal a été ouvert avant
l'installation. Suivez l'[étape 1 de l'installation](installation.md#etape-1-installer-docker),
puis ouvrez un nouveau terminal.

### Le terminal affiche « no configuration file provided »

Le terminal n'est pas ouvert dans le dossier de l'application. Suivez
l'[étape 3 de l'installation](installation.md#etape-3-ouvrir-un-terminal-dans-le-dossier).

### Le terminal affiche « port is already allocated »

Un autre programme utilise déjà l'adresse de l'application (port 8080 ou
8000), souvent une ancienne copie de l'application encore lancée. Arrêtez
cette autre copie avec `docker compose down` dans son dossier, puis
relancez.

### Le terminal affiche « permission denied » (Linux)

Votre compte n'a pas le droit d'utiliser Docker. Ajoutez `sudo` devant la
commande (par exemple `sudo docker compose up -d`) et tapez votre mot de
passe.
