# 6. Arrêter et relancer

L'application continue de tourner en arrière-plan même quand vous fermez
l'onglet du navigateur. Pensez à l'arrêter quand vous avez fini.

## Arrêter l'application

Ouvrez un terminal dans le dossier de l'application (comme à
l'[étape 3 de l'installation](installation.md#etape-3-ouvrir-un-terminal-dans-le-dossier))
et lancez :

```bash
docker compose down
```

Le terminal affiche des lignes qui se terminent par `Removed` : c'est
arrêté. Sous Windows et macOS, vous pouvez ensuite fermer Docker Desktop.

!!! info "Rien n'est perdu"
    L'arrêt ne supprime ni vos photos ni l'index : les photos déjà
    préparées n'auront pas à l'être de nouveau.

## Relancer l'application

1. Sous Windows et macOS, ouvrez **Docker Desktop** et attendez qu'il soit
   prêt.
2. Ouvrez un terminal dans le dossier de l'application et lancez :

    ```bash
    docker compose up -d
    ```

3. Ouvrez <http://localhost:8080> dans votre navigateur.

Pas besoin de refaire l'indexation : vous pouvez chercher tout de suite.

## Récapitulatif des commandes

| Je veux… | Commande |
|---|---|
| lancer l'application la première fois, ou après une mise à jour | `docker compose up --build -d` |
| relancer l'application | `docker compose up -d` |
| arrêter l'application | `docker compose down` |
| savoir si l'application tourne | `docker compose ps` |

`docker compose ps` affiche deux lignes, `backend` et `frontend`, avec
`Up` dans la colonne `STATUS` quand tout tourne. Si rien ne s'affiche,
l'application est arrêtée.

## Mettre à jour l'application

Quand une nouvelle version est disponible :

=== "Version téléchargée en ZIP"

    1. Arrêtez l'application (`docker compose down`).
    2. Téléchargez le nouveau ZIP et extrayez-le (voir
       [Installer](installation.md#etape-2-telecharger-lapplication)).
    3. Copiez le dossier **`data`** de l'ancienne version dans la nouvelle :
       il contient l'index. Sans lui, il faudra refaire l'indexation.
    4. Copiez aussi vos propres photos du dossier `dataset` si vous en
       aviez ajouté.
    5. Dans le nouveau dossier, lancez `docker compose up --build -d`.

=== "Version récupérée avec git"

    ```bash
    git pull
    docker compose up --build -d
    ```
