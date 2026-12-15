# Glossaire

Les mots techniques rencontrés dans ce manuel, expliqués simplement.

**Aspect**
:   Le nom de l'application, affiché en haut de l'écran. Le projet
    s'appelle V-CROP RAG.

**Docker**
:   Logiciel gratuit qui installe et lance l'application avec tout ce dont
    elle a besoin, sans rien installer d'autre sur votre ordinateur. Sous
    Windows et macOS, il s'appelle **Docker Desktop**.

**Index**
:   L'endroit où l'application range les descriptions de vos photos, pour
    pouvoir les comparer très vite. Il est conservé dans le dossier `data`
    de l'application.

**Indexation**
:   L'étape où l'intelligence artificielle regarde chaque photo et écrit ce
    qu'elle voit. Elle se lance avec le bouton **Indexer** et n'est faite
    qu'une fois par photo. Voir [Préparer les images](indexation.md).

**Intelligence artificielle (IA)**
:   Ici, deux programmes qui tournent sur un serveur de l'IUT : l'un
    **regarde les photos** et les décrit avec des phrases, l'autre
    **transforme les phrases** pour pouvoir comparer leur sens.

**localhost**
:   Adresse qui veut dire « cet ordinateur ». <http://localhost:8080>
    ouvre l'application qui tourne sur votre propre machine.

**Ollama**
:   Le logiciel qui fait tourner l'intelligence artificielle sur le serveur
    de l'IUT. Son nom apparaît dans le message « Serveur Ollama
    injoignable ».

**Rang**
:   La place d'une photo dans les résultats : `#1` est la plus proche de
    votre description.

**Recherche (ou requête)**
:   La phrase que vous écrivez pour décrire la photo voulue.

**Réseau de l'IUT**
:   Le réseau informatique de l'IUT (Wi-Fi ou câble). Le serveur
    d'intelligence artificielle n'est joignable que depuis ce réseau.

**Score**
:   Nombre affiché pour chaque résultat : plus il est grand, plus la photo
    ressemble à votre description. Voir [Lire les résultats](resultats.md#le-score).

**Terminal**
:   Fenêtre où l'on tape des commandes au lieu de cliquer. Il sert à lancer
    et arrêter l'application. Voir
    [Installer](installation.md#etape-3-ouvrir-un-terminal-dans-le-dossier).

**Texte trouvé**
:   La phrase écrite par l'IA sur l'élément de la photo le plus proche de
    votre recherche. Elle explique pourquoi la photo a été choisie.

**Token**
:   Petit morceau de texte (un bout de mot, un mot court ou un signe de
    ponctuation). L'IA écrit ses descriptions un token après l'autre : la
    vitesse affichée pendant l'indexation, en « tokens/s », indique combien
    elle en écrit par seconde. Voir [Préparer les images](indexation.md#3-suivre-la-progression).
