# Présentation

Bienvenue dans le manuel utilisateur d'**Aspect**, l'application de
recherche d'images du projet V-CROP RAG. Ce manuel est écrit pour une
personne qui n'a jamais utilisé d'outil d'intelligence artificielle : aucune
connaissance technique n'est nécessaire pour le suivre.

## À quoi sert l'application

Aspect sert à **retrouver une photo en décrivant ce qu'elle contient**, avec
vos propres mots. Vous écrivez par exemple « un vélo garé contre un mur » et
l'application vous montre les photos qui correspondent le mieux.

Pas besoin de connaître le nom du fichier ni d'avoir classé vos photos dans
des dossiers : l'application a « regardé » chaque photo à l'avance et sait
ce qu'il y a dessus.

![Écran d'accueil d'Aspect](../images/01-accueil.png){ .capture }

## Ce qui la rend différente

Une recherche d'image classique retient surtout le thème général d'une
photo : « une plage ». Un petit détail, comme un parasol rouge au fond, passe
inaperçu.

Aspect découpe chaque photo en **éléments** : le sujet principal, le décor,
et chaque objet visible avec sa couleur. Une recherche peut donc retrouver
une photo grâce à un détail qui n'en est pas le sujet.

```mermaid
flowchart LR
    P["Une photo de plage"] --> S["Sujet principal :<br/>un parasol sur le sable"]
    P --> D["Décor :<br/>ciel bleu, mer"]
    P --> O1["Objet :<br/>parasol rouge"]
    P --> O2["Objet :<br/>chaise longue blanche"]
```

Chaque élément est rangé séparément. Si vous cherchez « une chaise longue
blanche », la photo est retrouvée même si la chaise n'est qu'un détail.

## Comment ça marche, en deux temps

```mermaid
flowchart TB
    subgraph T1["1. Préparation (une seule fois)"]
        direction LR
        A["Vos photos"] --> B["L'IA regarde chaque photo<br/>et écrit ce qu'elle voit"]
        B --> C[("Index :<br/>les descriptions rangées")]
    end
    subgraph T2["2. Recherche (à chaque fois)"]
        direction LR
        D["Votre phrase"] --> E["Comparaison avec<br/>toutes les descriptions"]
        E --> F["Les 5 photos<br/>les plus proches"]
    end
    C --> E
```

1. **La préparation**, appelée *indexation* : une intelligence artificielle
   regarde chaque photo et écrit ce qu'elle y voit. C'est l'étape lente
   (une à deux minutes par photo), mais elle n'est faite qu'une fois.
2. **La recherche** : votre phrase est comparée à toutes ces descriptions.
   C'est rapide (en général moins d'une seconde).

L'application ne cherche pas des mots identiques : elle compare le **sens**
des phrases. « un vélo garé contre un mur » retrouve aussi une photo décrite
comme « un vélo noir appuyé contre un mur ».

## Ce qu'il vous faut

| Besoin | Pourquoi |
|---|---|
| Un ordinateur Windows, macOS ou Linux | pour faire tourner l'application |
| Le logiciel **Docker** | il installe et lance l'application en une commande (voir [Installer](installation.md)) |
| Une connexion au **réseau de l'IUT** | l'intelligence artificielle tourne sur un serveur de l'IUT, pas sur votre ordinateur |
| Un navigateur web (Firefox, Chrome, Edge…) | l'application s'utilise comme un site web |

!!! info "Vos photos restent chez vous"
    Une fois installée, l'application n'utilise aucun service sur Internet :
    les photos sont envoyées uniquement au serveur de l'IUT pour être
    décrites.

## Le parcours, étape par étape

Ce manuel suit l'ordre dans lequel vous allez utiliser l'application.

```mermaid
flowchart LR
    I["1. Installer"] --> E["2. Découvrir<br/>l'écran"]
    E --> X["3. Préparer<br/>les images"]
    X --> R["4. Rechercher"]
    R --> L["5. Lire les<br/>résultats"]
    L --> A["6. Arrêter"]
    L -.->|nouvelle recherche| R
```

| Étape | Page | Ce que vous allez faire |
|---|---|---|
| 1 | [Installer l'application](installation.md) | installer Docker, récupérer l'application, la lancer |
| 2 | [Découvrir l'écran](interface.md) | repérer les boutons de l'application |
| 3 | [Préparer les images](indexation.md) | faire décrire vos photos par l'IA (une seule fois) |
| 4 | [Rechercher une image](recherche.md) | écrire une description et lancer la recherche |
| 5 | [Lire les résultats](resultats.md) | comprendre le rang, le score et le texte affichés |
| 6 | [Arrêter et relancer](arreter.md) | éteindre l'application et la rallumer plus tard |

En cas de souci, la page [Que faire si…](faq.md) liste les messages
d'erreur et leur solution. Les mots techniques sont expliqués dans le
[Glossaire](glossaire.md).
