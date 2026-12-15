# Que faire si…

Cette page liste les problèmes que vous pouvez rencontrer, avec le message
exact affiché et la marche à suivre. Ils ont tous été rencontrés pendant le
projet, ou reproduits exprès pendant les essais pour vérifier le message.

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
   peut être momentanément indisponible.
3. Si l'erreur persiste alors que vous êtes bien à l'IUT, la configuration
   de l'application est peut-être en cause : transmettez la page
   [Utilisation pour les développeurs](../technique/utilisation-developpeur.md#configuration)
   à la personne qui a installé l'application.

### « Le serveur Ollama met trop de temps à répondre, réessayer »

![Message « Le serveur Ollama met trop de temps à répondre »](../images/erreur-delai.png){ .capture width="560" }

**Ce que ça veut dire** : le serveur de l'IUT a bien été joint, mais il
n'a pas répondu dans le temps prévu (10 secondes). Il est sans doute
très occupé : il est partagé entre plusieurs personnes.

**Que faire** :

1. Relancez la même recherche quelques instants plus tard : la plupart du
   temps, elle passe.
2. Si le message revient à chaque recherche, le temps d'attente peut être
   allongé dans la configuration de l'application
   (`VCROP_SEARCH_TIMEOUT_S`) : transmettez la page
   [Utilisation pour les développeurs](../technique/utilisation-developpeur.md#configuration)
   à la personne qui a installé l'application.

### « Erreur du serveur Ollama (HTTP 500) : … »

![Message « Erreur du serveur Ollama (HTTP 500) »](../images/erreur-ollama-500.png){ .capture width="560" }

**Ce que ça veut dire** : le serveur de l'IUT a reçu la recherche, mais il
a échoué en la traitant. La fin du message, en anglais, donne la raison
qu'il a indiquée : sur la capture, il manque de mémoire. Le chiffre
(ici 500) est le code d'erreur renvoyé par le serveur.

**Que faire** :

1. Réessayez dans quelques minutes : ce genre de panne est souvent
   passager, par exemple quand le serveur est surchargé.
2. Si l'erreur persiste, notez le message complet et transmettez-le à la
   personne qui a installé l'application : il dit au responsable du
   serveur ce qui ne va pas.

### « Modèle introuvable sur le serveur Ollama : … »

![Message « Modèle introuvable sur le serveur Ollama »](../images/erreur-modele.png){ .capture width="560" }

**Ce que ça veut dire** : le serveur de l'IUT répond, mais le programme
d'intelligence artificielle que l'application lui demande d'utiliser (le
*modèle*) n'y est pas installé. Son nom est donné entre guillemets à la
fin du message, ici `demo`. Soit le nom est mal écrit dans la
configuration de l'application, soit le modèle a été retiré du serveur.

**Que faire** :

1. **Réessayer ne sert à rien** : l'erreur ne disparaîtra pas toute seule,
   elle reviendra à chaque recherche tant que la configuration ou le
   serveur ne sont pas corrigés.
2. Transmettez le message exact à la personne qui a installé
   l'application. Elle doit corriger le nom du modèle dans la
   configuration (`VCROP_EMBEDDING_MODEL`, voir
   [Utilisation pour les développeurs](../technique/utilisation-developpeur.md#configuration)),
   ou faire installer le modèle sur le serveur.

### « Réponse invalide du serveur Ollama »

![Message « Réponse invalide du serveur Ollama »](../images/erreur-reponse-invalide.png){ .capture width="560" }

**Ce que ça veut dire** : quelque chose a répondu à l'adresse du serveur
d'intelligence artificielle, mais l'application ne comprend pas sa
réponse. Souvent, l'adresse configurée ne mène pas au bon serveur.

**Que faire** :

1. Réessayez une fois : un incident passager sur le réseau peut produire
   ce message.
2. S'il revient, l'adresse du serveur dans la configuration est
   probablement mauvaise (`VCROP_OLLAMA_URL`) : transmettez la page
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
| **Indexation interrompue** : « Modèle introuvable sur le serveur Ollama : … » | le programme d'IA qui décrit les photos n'est pas installé sur le serveur de l'IUT, ou son nom est mal écrit dans la configuration. L'indexation s'arrête dès la première photo, car toutes les suivantes échoueraient de la même façon | **réessayer ne sert à rien** : transmettez le message à la personne qui a installé l'application (nom du modèle dans `VCROP_VLM_MODEL`, voir [Modèle introuvable](#modele-introuvable-sur-le-serveur-ollama) ci-dessus). Une fois corrigé, cliquez sur **Indexer** : les photos déjà traitées sont gardées |
| **Indexation interrompue** : « Erreur inattendue : … » | un problème que l'application n'a pas prévu a arrêté l'indexation | cliquez de nouveau sur **Indexer** : elle reprend où elle s'était arrêtée. Si le message revient, notez-le et transmettez-le à la personne qui a installé l'application |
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
