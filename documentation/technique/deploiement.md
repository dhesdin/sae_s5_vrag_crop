# Déploiement applicatif (Docker)

Le déploiement de l'application complète (interface, API, moteur) relève du
Bloc C (LEVITRE Mathys). Il est sur main depuis le 08/12/2026.

## Prérequis

- Docker et Docker Compose ;
- un index dans `data/chroma` (voir
  [Préparer les images](../utilisateur/indexation.md)) : sans lui,
  la recherche répond « Index de recherche absent » ;
- un serveur Ollama joignable depuis le conteneur : celui de l'IUT par
  défaut, donc le réseau de l'IUT.

## Lancer

Depuis la racine du dépôt :

```bash
docker compose up --build
```

- interface : <http://localhost:8080>
- API : <http://localhost:8000> (documentation interactive sur
  <http://localhost:8000/docs>)

## Les deux services

| Service | Image | Port | Rôle |
|---|---|---|---|
| `backend` | `docker/Dockerfile.backend` (Python 3.12) | 8000 | API FastAPI (`python -m backend.main`), moteur de recherche et ChromaDB embarqué |
| `frontend` | `docker/Dockerfile` (Node) | 8080 | interface Vue construite (`npm run build`) et servie en statique par `http-server` |

Le backend copie le dépôt dans `/app` et l'installe en mode éditable :
`config.py` calcule la racine du projet à partir de l'emplacement des
sources, et y cherche `data/chroma` et `dataset/`. Les images du dataset
sont donc dans l'image, et l'API les sert sur `/dataset/<image>`.

Le dossier `data/` est exclu de l'image (`.dockerignore`) et monté depuis
la machine (`./data:/app/data`). Un index construit sur la machine est donc
lu directement par l'API, sans reconstruire l'image.

## Adresse d'Ollama

Le service `backend` reçoit `VCROP_OLLAMA_URL` seulement si elle est
définie sur la machine. Docker Compose la lit dans l'environnement du shell
et dans le fichier `.env` à la racine. Si elle n'est définie nulle part, le
backend utilise la valeur par défaut de `config.py`, le serveur de l'IUT.

!!! warning "`localhost` ne marche pas depuis le conteneur"
    Avec `VCROP_OLLAMA_URL=http://localhost:11434` dans `.env`, le backend
    cherche Ollama dans son propre conteneur et la recherche répond
    « Serveur Ollama injoignable ». Supprimez la ligne pour utiliser le
    serveur de l'IUT. Après toute modification de `.env`, recréez le
    conteneur : `docker compose up -d --force-recreate backend`.

Pour utiliser un Ollama installé sur la machine qui fait tourner Docker :

| Docker | `VCROP_OLLAMA_URL` |
|---|---|
| Docker Desktop (Windows, macOS) | `http://host.docker.internal:11434` |
| Docker Engine (Linux) | `http://172.17.0.1:11434` |

Sous Linux, Ollama doit aussi accepter les connexions des conteneurs. Lancer
`sudo systemctl edit ollama`, ajouter ces lignes, puis
`sudo systemctl restart ollama` :

```ini
[Service]
Environment="OLLAMA_HOST=0.0.0.0"
```

Ollama devient alors joignable depuis le réseau local : à éviter sur un
réseau public.

## Adresse de l'API vue par l'interface

L'interface appelle l'API à l'adresse fixée au build par `VITE_API_URL`,
`http://localhost:8000` par défaut (`frontend/src/scripts/api.ts`). Cette
adresse est résolue par le navigateur : elle fonctionne quand l'interface
est ouverte sur la machine qui fait tourner Docker. Depuis un autre poste,
le navigateur cherche l'API sur ce poste et affiche « API injoignable ».

L'API n'accepte par ailleurs que trois origines (CORS) :
`http://localhost:5173`, `http://127.0.0.1:5173` et `http://localhost:8080`
(`backend/app.py`). Ouvrir l'interface par une autre adresse demanderait
d'ajouter cette origine et de reconstruire l'interface avec la bonne
`VITE_API_URL`.

## Lancer sans Docker (développement)

```bash
python -m backend.main            # API sur le port 8000
cd frontend && npm install && npm run dev   # interface Vite sur le port 5173
```

L'API lit alors `.env` directement (`config.py`), et `localhost` y désigne
bien la machine : un Ollama local fonctionne dans ce mode.

<!-- TODO (Mathys) : relire et compléter. -->
