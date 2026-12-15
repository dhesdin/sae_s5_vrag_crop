# Points d'avancement du projet V-CROP RAG - PARTIE B : Infra & données

## 10/09/26
- rectifications apportées au main suite à une mauvaise compréhension de la répartition des tâches sur un sujet à la frontière entre parties A et B.
- Construction de la partie commune (pour OllamaVLM, OllamaEmbedding, OllamaLLM)

## 11/09/26
- panne matérielle, perte de la connexion de mon disque dur contenant toutes mes données liées à la SAE (entre autres) et la partition Linux en dual boot.

## 13/09/26
- Tests de fonctionnement des différents modèles en local (qwen3:1.7b, gemma3:1b, qwen3-vl:2B-instruct, embeddinggemma:latest)
- Insertion du fichier ollama_wrapper_iut.py
- Création des interfaces BaseVLM et BaseEmbedding
- Création des adaptateurs OllamaVLM et OllamaEmbedding + tests
- MAJ du monitoring (Sprint 00)

## 21/09/26
- Réflexion en commun sur la méthode utilisée afin d'intégrer la documentation utilisateur. Choix arrêté sur mkdoc et l'intégration continue avec Git.

## 22/09/26
- Relecture du code et mise en commun des implémentations.
- Développements et recherches sur ChromaDB et sur la méthode pour implémenter les classes en minimisant les dépendances aux choix de base.
- Développement des tests d'initialisation d'une collection persistante et de l'envoi de données à chroma en mock
- Réalisation des tests sur id invalide

## 23/09/26 et 24/09/26
- Avancée sur le développement d'une classe ChromaVectorIndex héritant de BaseVectorIndex afin de laisser la possibilité de changer de base ultérieurement
- Développement des tests et des mocks sur ChromaVectorIndex

## 25/09/26
- Réalisation de tests d'intégration en utilisant réellement chromadb
- Interrogation écrite (avec Mme Pacou) et présentation du fonctionnement demandé au niveau de l'interaction IA <-> fichiers

## 08/10/26
- Réimprégnation du code et du contexte
- Création d'un script de test pour un appel réel du modèle d'embedding
- Maj des sprints
- Recherches sur Asynchronisation de VLM et Embeddings

Difficultés rencontrées sur la semaine:
- A titre personnel, la taille des créneaux complique un peu l'avancée. Le temps de se réimprégner du code et de faire le point avec l'équipe, le créneau est déjà bien engagé.

## 11/10/26
- Asynchronisation de VLM et Embeddings + Ollama Wrapper IUT
- maj des fichiers et des tests
- maj des scripts et test en local
*A Faire: Sprint 2 = tester les scripts à l'IUT*

## 12/11/26
- Configuration : URL d'Ollama et noms des modèles lus depuis `.env`
- Ajout de `exists()` dans l'interface `BaseVectorIndex` et dans `ChromaVectorIndex`, avec les tests

## 26/11/26
- `add` remplacé par `upsert` : réindexer un id remplace l'entrée au lieu d'être ignoré (PR #23)
- Score de similarité cosinus (`1 − distance / 2`) dans les résultats de recherche (PR #27)
- Script de test : des espaces en plus changent le vecteur d'embedding (point de départ de la normalisation)
- MAJ des user stories Bloc B du sprint 3

## 08/12/26
- Température du VLM configurable (`VCROP_VLM_TEMPERATURE`, 0 par défaut) et essai 9 (PR #33)
- Indexation depuis l'interface, en tâche de fond : `IndexingState`, routes `GET` / `POST /indexing/`, bouton avec barre de progression et alerte de fin, dataset monté dans Docker (PR #36)

## 09/12/26
- Essai 10 : indexation complète depuis le bouton à température 0 (29 images sur 30 en 62 min, échec reproductible de `beach_1.jpg` sur une boucle de répétition)
- MAJ du sprint 3

## 10/12/26
- Normalisation du texte avant embedding (PR #39)
- Sortie structurée (schéma JSON) branchée sur l'indexation du bouton, à la suite du travail de Valentin (PR #40)

## 14/12/26
- Exceptions Ollama distinctes (injoignable, délai dépassé, erreur HTTP, modèle introuvable) ; politique saut / arrêt de l'indexation ; codes HTTP et messages de l'API ; affichage dans le front (PR #41)
- Essai 11 : réaction de l'application à une erreur 500 d'Ollama, démontrée avec un faux serveur Ollama

## 15/12/26
- Métriques d'inférence : temps et tokens/s du VLM à l'indexation, temps de recherche (`Server-Timing`), affichés dans l'interface
- Essai 12 : vitesse stable de 22,5 tokens/s, environ 24 s fixes par image ; `beach_1.jpg` s'indexe désormais grâce à la sortie structurée
- Délais d'attente d'Ollama configurables dans `.env` (PR #43)
- Mode thinking (`think`, `VCROP_VLM_THINK=false`), détection d'une réponse coupée (`done_reason: "length"`), documentation de la fenêtre de contexte et du choix sans streaming
- Essai 13 : fenêtre réellement chargée de 4 096 tokens (et non 262 144), prompt d'indexation de 1 600 tokens, `think: true` refusé par `qwen3-vl:8b-instruct` (HTTP 400)
- Hyperparamètres de la recherche (éléments par image, longueur de la requête, bonus de label) lus dans `.env`, plus aucun réglage en dur dans le code (PR #45)
- Documentation technique mise à jour : erreurs (502 / 503 / 504) et politique de l'indexation corrigées, API d'indexation et métriques, `Server-Timing`, essais 10 à 13, choix de conception du Bloc B et du stockage (PR #46)
- Limite de génération du VLM (`num_predict: 1500`, `VCROP_VLM_NUM_PREDICT`) contre les boucles de répétition, vérifiée à l'IUT (PR #47)
- Essai 16 : 103 requêtes valides et absurdes envoyées à l'API (statistiques, percentiles, tableau de seuils)
- Seuil de similarité appliqué à 0,60 (`VCROP_MIN_SIMILARITY`) : une requête sans réponse ne renvoie plus d'images (96 % des requêtes absurdes, 84 % des valides gardées)



