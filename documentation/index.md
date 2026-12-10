# V-CROP RAG

Recherche d'images par leurs éléments constitutifs.

## Par où commencer

<div class="grid cards" markdown>

-   :material-account:{ .lg .middle } **Vous voulez utiliser l'application**

    ---

    Installer, préparer les photos, chercher une image et lire les
    résultats, pas à pas et sans connaissance technique.

    [:octicons-arrow-right-24: Manuel utilisateur](utilisateur/index.md)

-   :material-code-braces:{ .lg .middle } **Vous travaillez sur le code**

    ---

    Architecture, schéma de données, choix techniques, essais, scripts et
    API.

    [:octicons-arrow-right-24: Documentation technique](technique/architecture.md)

</div>

## Le principe

L'idée de départ est simple : une recherche d'image classique résume une
photo en un seul vecteur, ce qui noie les détails. Un parasol rouge au fond
d'une photo de plage passe inaperçu. Ici, chaque image est décrite par un VLM
(sujet principal, décor, objets avec couleur et état), puis **chaque élément
reçoit son propre embedding**. Une requête comme « un mètre ruban » peut donc
retrouver une photo d'établi même si le mètre n'en est pas le sujet.

## Où en est le projet (08/12/2026)

L'application fonctionne de bout en bout : interface web, API, moteur de
recherche et index, lancés ensemble avec Docker Compose.

- les 30 images du dataset ont été indexées sur le serveur Ollama de l'IUT
  (30 réussies, 0 échec, environ 26 minutes au total) ;
- une indexation interrompue reprend là où elle s'était arrêtée : les images
  déjà indexées sont sautées ;
- la recherche a été évaluée sur 10 requêtes : l'image attendue apparaît
  dans les 3 premiers résultats pour 9 requêtes sur 10 ;
- une requête répond en 0,12 à 0,28 s une fois le modèle chargé ;
- le classement combine la distance vectorielle et une métadonnée : un
  objet dont le label est un mot de la requête gagne un bonus ;
- l'interface web (Vue) envoie la requête à l'API (FastAPI), qui appelle le
  moteur et renvoie les images avec leur rang et leur score.

Ce qui n'est pas encore fait : l'évaluation sur 10 requêtes n'a pas été
relancée depuis l'ajout du bonus de label et du réglage de la température du
VLM, la métrique cosinus n'est pas configurée explicitement dans ChromaDB, et
la recherche reste sensible aux synonymes. Le détail des mesures est dans
[Essais et mesures](technique/essais.md).

## Équipe

| Membre | Bloc | Rôle |
|---|---|---|
| DHESDIN Valentin | A - Perception & Retrieval | schéma, prompt, parsing, indexation, recherche |
| GOBFERT Frédéric | B - Infra & données | accès aux modèles Ollama, stockage ChromaDB |
| LEVITRE Mathys | C - Interface & livraison | interface web, API, Docker |

## Organisation de la documentation

- **Manuel utilisateur** : pour la personne qui utilise l'application,
  sans connaissance technique. Il suit l'ordre chronologique : installer,
  découvrir l'écran, préparer les images, rechercher, lire les résultats,
  arrêter. Point d'entrée : [Présentation](utilisateur/index.md).
- **Documentation technique** : architecture en blocs, schéma de données,
  choix techniques, stockage vectoriel, essais réels, déploiement, et
  utilisation des scripts et de l'API.
  Point d'entrée : [Architecture](technique/architecture.md).

Le suivi semaine par semaine (sprints, journaux de bord, sorties brutes des
essais) n'est pas sur ce site mais dans le dossier `docs/` du dépôt.

Code source : [dhesdin/sae_s5_vrag_crop](https://github.com/dhesdin/sae_s5_vrag_crop)

SAE BUT3 Application Intelligente, IUT du Littoral.
