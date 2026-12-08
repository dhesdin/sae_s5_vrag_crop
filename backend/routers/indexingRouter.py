from fastapi import APIRouter, HTTPException

from backend.models.IndexingStatus import IndexingStatus
from v_crop_rag.service.indexing_service import IndexingAlreadyRunningError, get_indexing_state, start_indexing


class IndexingRouter(APIRouter):
    def __init__(self) -> None:
        super().__init__(prefix="/indexing", tags=["indexing"])
        self._register_endpoints()

    def _register_endpoints(self) -> None:
        """Fonction permettant d'enregistrer toutes les routes au sein du router."""
        self.get("/", response_model=IndexingStatus)(self.get_status)
        self.post("/", response_model=IndexingStatus, status_code=202)(self.start)

    async def get_status(self) -> IndexingStatus:
        """
        Fonction renvoyant l'état de l'indexation, interrogée régulièrement par le front.

        Returns
        -------
        IndexingStatus
            L'état actuel : "idle" si aucune indexation n'a été lancée depuis le démarrage du backend
        """
        return IndexingStatus(**get_indexing_state())

    async def start(self) -> IndexingStatus:
        """
        Fonction lançant l'indexation du dataset en tâche de fond. Répond tout de suite (202),
        sans attendre la fin : seules les images pas encore indexées seront traitées.

        Returns
        -------
        IndexingStatus
            L'état juste après le lancement ("running", avec le nombre total d'images)

        Raises
        ------
        HTTPException
            409 si une indexation est déjà en cours, 500 si le dossier dataset est absent
        """
        try:
            start_indexing()
        except IndexingAlreadyRunningError as e:
            raise HTTPException(status_code=409, detail="Indexation déjà en cours") from e
        except FileNotFoundError as e:
            raise HTTPException(status_code=500, detail="Dossier dataset absent") from e

        return IndexingStatus(**get_indexing_state())
