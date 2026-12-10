# 1. Installer l'application

Cette page vous guide de zéro jusqu'à l'application ouverte dans votre
navigateur. L'installation se fait **une seule fois**.

```mermaid
flowchart LR
    A["Étape 1<br/>Installer Docker"] --> B["Étape 2<br/>Télécharger<br/>l'application"]
    B --> C["Étape 3<br/>Ouvrir un terminal<br/>dans le dossier"]
    C --> D["Étape 4<br/>Lancer<br/>l'application"]
    D --> E["Étape 5<br/>Ouvrir le<br/>navigateur"]
```

!!! tip "Le terminal, c'est quoi ?"
    Deux étapes demandent de taper une commande dans un **terminal** : une
    fenêtre où l'on écrit des instructions au lieu de cliquer. Il suffit de
    copier la commande (bouton :material-content-copy: à droite du bloc
    gris), de la coller dans le terminal, puis d'appuyer sur ++enter++.

## Étape 1 : installer Docker

**Docker** est un logiciel gratuit qui installe et lance l'application à
votre place, avec tout ce dont elle a besoin. Vous n'avez rien d'autre à
installer.

=== "Windows"

    1. Téléchargez **Docker Desktop** sur
       <https://docs.docker.com/desktop/setup/install/windows-install/>.
    2. Lancez le fichier téléchargé et suivez l'assistant d'installation
       (gardez les options proposées par défaut).
    3. Redémarrez l'ordinateur si l'assistant le demande.
    4. Ouvrez **Docker Desktop** depuis le menu Démarrer et attendez que
       la fenêtre indique que Docker est prêt.

=== "macOS"

    1. Téléchargez **Docker Desktop** sur
       <https://docs.docker.com/desktop/setup/install/mac-install/>, en
       choisissant la version de votre processeur (Apple ou Intel).
    2. Ouvrez le fichier `.dmg` et faites glisser Docker dans le dossier
       **Applications**.
    3. Ouvrez **Docker** depuis le dossier Applications et attendez que
       l'icône de la baleine en haut de l'écran indique que Docker est prêt.

=== "Linux"

    Installez **Docker Engine** et le module **Compose** en suivant la page
    de votre distribution sur <https://docs.docker.com/engine/install/>.
    Sur Ubuntu, la documentation officielle donne les commandes à copier.

!!! warning "Docker doit être ouvert"
    Sous Windows et macOS, Docker Desktop doit être **ouvert** chaque fois
    que vous utilisez l'application. S'il est fermé, les commandes de
    cette page échouent.

Pour vérifier que Docker est prêt, ouvrez un terminal (voir l'étape 3) et
tapez :

```bash
docker compose version
```

Une ligne du type `Docker Compose version v2…` doit s'afficher.

## Étape 2 : télécharger l'application

=== "Sans connaissance technique (fichier ZIP)"

    1. Ouvrez la page du projet :
       <https://github.com/dhesdin/sae_s5_vrag_crop>.
    2. Cliquez sur le bouton vert **Code**, puis sur **Download ZIP**.
    3. Ouvrez le fichier téléchargé et **extrayez** son contenu (clic droit,
       puis « Extraire tout » sous Windows ; double-clic sous macOS).
    4. Vous obtenez un dossier nommé `sae_s5_vrag_crop-main`. Placez-le où
       vous voulez, par exemple dans vos Documents.

=== "Avec git"

    ```bash
    git clone https://github.com/dhesdin/sae_s5_vrag_crop.git
    ```

    Le dossier s'appelle alors `sae_s5_vrag_crop`.

Le dossier contient déjà **30 photos d'exemple** (dans le sous-dossier
`dataset`) pour essayer l'application tout de suite.

## Étape 3 : ouvrir un terminal dans le dossier

Le terminal doit être ouvert **dans le dossier de l'application**.

=== "Windows"

    Dans l'Explorateur de fichiers, faites un clic droit sur le dossier de
    l'application, puis **Ouvrir dans le Terminal**.

=== "macOS"

    Dans le Finder, faites un clic droit (ou ++ctrl++ + clic) sur le
    dossier de l'application, puis **Services** et **Nouveau terminal au
    dossier**.

=== "Linux"

    Dans le gestionnaire de fichiers, ouvrez le dossier de l'application,
    faites un clic droit dans une zone vide, puis **Ouvrir dans un
    terminal**.

## Étape 4 : lancer l'application

Dans le terminal, copiez et lancez cette commande :

```bash
docker compose up --build -d
```

La **première fois**, Docker télécharge et prépare tout ce qu'il faut :
cela prend plusieurs minutes et beaucoup de lignes défilent. C'est normal.
Les fois suivantes, ce sera beaucoup plus rapide.

C'est terminé quand le terminal vous rend la main et affiche deux lignes qui
se terminent par `Started` (le début du nom dépend du nom de votre
dossier) :

```text
 Container sae_s5_vrag_crop-backend-1 Started
 Container sae_s5_vrag_crop-frontend-1 Started
```

!!! note "Deux morceaux qui travaillent ensemble"
    L'application est composée de deux parties lancées ensemble par
    Docker : l'**interface** (ce que vous voyez dans le navigateur) et le
    **moteur** (qui fait les recherches et parle à l'intelligence
    artificielle). Vous n'avez pas à vous en occuper.

## Étape 5 : ouvrir l'application

Ouvrez votre navigateur et allez à l'adresse :

**<http://localhost:8080>**

Vous devez voir cet écran :

![Écran d'accueil d'Aspect](../images/01-accueil.png){ .capture }

`localhost` veut dire « cet ordinateur » : l'application tourne chez vous,
pas sur Internet. Pensez à ajouter cette adresse à vos favoris.

## Et maintenant ?

L'application est installée. Avant la première recherche, il faut
**préparer les images** une fois (étape 3 du parcours). Commencez par
[découvrir l'écran](interface.md), puis passez à
[Préparer les images](indexation.md).

!!! info "Hors du réseau de l'IUT"
    L'application a besoin du serveur d'intelligence artificielle de l'IUT,
    joignable uniquement depuis le réseau de l'IUT. Elle se lance chez vous,
    mais la préparation des images et la recherche affichent alors une
    erreur (voir [Que faire si…](faq.md#serveur-ollama-injoignable-reseau-iut-requis)). Faire
    tourner l'IA sur votre propre ordinateur est possible mais demande une
    configuration technique, décrite dans la
    [documentation technique](../technique/utilisation-developpeur.md#configuration).
