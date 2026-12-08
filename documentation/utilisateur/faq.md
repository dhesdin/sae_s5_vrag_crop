# FAQ / erreurs courantes

Les problèmes ci-dessous ont tous été rencontrés pendant le projet.

## « Ollama server is not running » ou erreur de connexion

Le serveur Ollama de l'IUT n'est joignable que depuis le réseau de l'IUT.
Depuis chez soi, il faut un Ollama local (voir
[Installation](installation.md#configurer-lacces-a-ollama)).

Les scripts et l'API lisent l'adresse dans `VCROP_OLLAMA_URL` (fichier
`.env` ou variable d'environnement), avec le serveur de l'IUT par défaut.
Si vous avez copié `.env.example` sans le modifier, l'adresse vaut
`http://10.X.X.X:XXXX` et ne mène nulle part.

## « Serveur Ollama injoignable » dans l'interface web

L'API a répondu 503 : le backend n'arrive pas à joindre Ollama. Trois
causes possibles :

- **vous n'êtes pas sur le réseau de l'IUT** : depuis votre machine,
  `curl -m 5 http://10.22.28.190:11434/api/tags` doit répondre ;
- **`VCROP_OLLAMA_URL=http://localhost:11434` dans `.env`** : Docker
  Compose transmet cette valeur au backend, et dans un conteneur
  `localhost` désigne le conteneur lui-même. Supprimez la ligne (le
  serveur de l'IUT est la valeur par défaut) ou mettez une adresse
  joignable depuis le conteneur ;
- **le `.env` a changé après le lancement** : les variables sont fixées à
  la création du conteneur, un simple redémarrage ne suffit pas. Lancez
  `docker compose up -d --force-recreate backend`.

Pour voir la valeur reçue par le backend :

```bash
docker compose exec backend sh -c 'echo $VCROP_OLLAMA_URL'
```

## « Index de recherche absent » dans l'interface web

L'API a répondu 500 : `data/chroma/chroma.sqlite3` n'existe pas. L'index
n'est pas versionné, un clone neuf n'en a pas. Lancez l'indexation (voir
[Indexer un dossier d'images](indexation.md)). Le dossier `data/` est monté
dans le conteneur du backend, l'index construit sur votre machine y est donc
visible directement.

## « API injoignable (backend lancé ?) » dans l'interface web

Le navigateur n'a pas pu joindre l'API. L'interface appelle
`http://localhost:8000`, c'est-à-dire la machine **du navigateur**. Si
l'interface est ouverte depuis un autre poste, elle cherche l'API sur ce
poste. L'API n'accepte par ailleurs que les origines `localhost:5173`,
`127.0.0.1:5173` et `localhost:8080` (CORS). Voir
[Déploiement applicatif](../technique/deploiement.md).

## `OllamaConnectionError` au premier appel du VLM, alors que le serveur répond

C'est un timeout. Le wrapper attend 60 s par défaut, et le premier appel au
VLM peut dépasser ce délai le temps que le modèle se charge (essai du
10/11/2026, `docs/essais/essai-1-timeout-vlm.md`). Les scripts d'indexation
passent `timeout_s=300`. Si vous écrivez votre propre script, faites pareil.

La recherche utilise un timeout de 10 s (`search_service.py`) : elle
n'appelle que le modèle d'embedding, plus rapide.

## L'indexation a été coupée en route

Relancez `python scripts/manual_dataset_index.py` : les images déjà
indexées en entier sont sautées. Si la coupure a eu lieu pendant l'écriture
d'une image, des entrées de l'ancienne description peuvent rester ; pour un
index propre, supprimez `data/chroma` et relancez tout.

## « data/chroma not found »

Le script d'évaluation a besoin d'un index. Lancez d'abord
`python scripts/manual_dataset_index.py`.

## Une image apparaît dans « failed »

Le VLM a renvoyé une réponse inutilisable : JSON cassé, champ obligatoire
absent, ou sujet principal vide. L'image est sautée et la raison est notée
(tronquée à 200 caractères). Avec la température par défaut (0), le VLM
répond en principe la même chose à chaque passage : relancer ne suffira
donc probablement pas. Une température plus haute (`VCROP_VLM_TEMPERATURE`)
donne une autre réponse, au prix de la reproductibilité.

## La recherche ne trouve pas une image qui contient pourtant l'objet

Deux causes vues sur les essais :

- **le mot n'est pas celui du VLM** : il a écrit « moto » ou « motocycle »
  là où la requête dit « scooter » ;
- **la requête est trop pauvre** : « un réverbère » ou « un lampadaire »
  échouent, « un lampadaire noir » marche, car le texte indexé était
  « lampadaire noir éteint ».

Ajouter la couleur ou essayer un synonyme aide souvent. Voir
[Rechercher une image](recherche.md#ecrire-une-bonne-requete).

## Les mêmes images reviennent sur des requêtes sans rapport

Oui, c'est une limite connue. Sur les 10 requêtes d'évaluation,
`workbench_1.jpg` apparaît 6 fois et `desktop_0.jpg` 4 fois : ces images
contiennent beaucoup de petits objets colorés, donc souvent un élément
« assez proche ». Il n'y a pas de seuil de distance pour les filtrer.

## Deux indexations de la même image ne donnent pas le même nombre d'entrées

C'était le cas avant le réglage de la température : `market_0.jpg` avait
donné 11 entrées au premier passage et 8 au second. Depuis, le VLM reçoit
une température de 0 par défaut. Deux descriptions de `desktop_0.jpg` à
température 0 sont sorties identiques, et différentes à température 1
(`docs/essais/essai-9-temperature.md`, une seule image testée).
