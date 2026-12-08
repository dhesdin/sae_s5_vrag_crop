# Installation & lancement

## Prérequis

- Python 3.10 ou plus récent (la CI tourne en 3.12).
- `make` et `git`.
- Pour lancer l'application complète (interface + API) : Docker et Docker
  Compose (voir [Déploiement applicatif](../technique/deploiement.md)).
- Pour les appels réels aux modèles : être sur le **réseau de l'IUT**, où
  tourne le serveur Ollama. Hors IUT, un Ollama local fonctionne aussi à
  condition d'avoir téléchargé les deux modèles.

Les tests unitaires n'ont besoin ni du réseau ni d'Ollama : ils utilisent de
faux modèles.

## Installer

```bash
git clone https://github.com/dhesdin/sae_s5_vrag_crop.git
cd sae_s5_vrag_crop
make setup
source .venv/bin/activate
```

`make setup` crée `.venv/` et installe le projet en mode éditable avec les
dépendances de développement (`pip install -e .[dev]`).

## Configurer l'accès à Ollama

La configuration est lue dans `src/v_crop_rag/config.py`, depuis des
variables d'environnement ou un fichier `.env` à la racine :

```bash
cp .env.example .env
```

| Variable | Rôle | Valeur par défaut |
|---|---|---|
| `VCROP_OLLAMA_URL` | Adresse du serveur Ollama | serveur de l'IUT |
| `VCROP_VLM_MODEL` | Modèle de vision | `qwen3-vl:8b-instruct` |
| `VCROP_EMBEDDING_MODEL` | Modèle d'embedding | `embeddinggemma:latest` |
| `VCROP_VLM_TEMPERATURE` | Température du VLM, entre 0 et 1 (0 = même image, même description) | `0` |

!!! warning "Adresse factice dans `.env.example`"
    `.env.example` contient `VCROP_OLLAMA_URL=http://10.X.X.X:XXXX`, une
    adresse à remplacer. Copié tel quel, le fichier rend Ollama injoignable.
    Mettez la vraie adresse, ou supprimez la ligne pour garder la valeur
    par défaut de `config.py` (le serveur de l'IUT).

!!! warning "Changer de modèle d'embedding"
    Les vecteurs de deux modèles différents ne sont pas comparables. Si
    `VCROP_EMBEDDING_MODEL` change, il faut supprimer l'index et tout
    réindexer.

Pour un Ollama local :

```bash
ollama pull qwen3-vl:8b-instruct
ollama pull embeddinggemma:latest
# puis dans .env : VCROP_OLLAMA_URL=http://localhost:11434
```

!!! warning "`localhost` et Docker"
    `localhost` convient aux scripts lancés sur votre machine. Le backend
    lancé par Docker Compose reçoit lui aussi cette valeur, mais dans un
    conteneur `localhost` désigne le conteneur lui-même : la recherche
    répond alors « Serveur Ollama injoignable ». Voir
    [FAQ](faq.md#serveur-ollama-injoignable-dans-linterface-web).

## Vérifier que tout marche

```bash
make test                        # 176 tests, sans réseau
python scripts/manual_vlm_test.py   # un appel réel au VLM (réseau IUT)
```

## Commandes utiles

| Commande | Effet |
|---|---|
| `make test` | Tests unitaires (`pytest tests/ -q`) |
| `make lint` | `ruff check` puis `ruff format --check` |
| `make format` | Reformate le code avec Ruff |
| `make clean` | Supprime les caches Python, pytest et Ruff |

Pour la suite : [indexer le dataset](indexation.md), puis
[lancer une recherche](recherche.md) depuis l'interface web ou depuis Python.
