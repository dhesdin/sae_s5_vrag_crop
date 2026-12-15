from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from backend.routers.indexingRouter import IndexingRouter
from backend.routers.requestsRouter import RequestsRouter
from backend.routers.responsesRouter import ResponsesRouter
from v_crop_rag.config import ROOT_DIR

# Front origins allowed to call the API: Vite dev server (5173) and Docker front (8080)
CORS_ORIGINS = ["http://localhost:5173", "http://127.0.0.1:5173", "http://localhost:8080"]


class App(FastAPI):
    def __init__(self) -> None:
        super().__init__(title="API")
        self.add_middleware(CORSMiddleware, allow_origins=CORS_ORIGINS, allow_methods=["*"], allow_headers=["*"], expose_headers=["Server-Timing"])
        self._register_endpoints()
        self._register_routers()
        # Dataset images, shown by the front as thumbnails: /dataset/<image>
        self.mount("/dataset", StaticFiles(directory=ROOT_DIR / "dataset"), name="dataset")

    def _register_routers(self) -> None:
        self.include_router(ResponsesRouter())
        self.include_router(RequestsRouter())
        self.include_router(IndexingRouter())

    def _register_endpoints(self) -> None:
        self.get("/", response_model=dict)(self.root)
        self.get("/health", response_model=dict)(self.health)

    async def root(self) -> dict:
        return {"message": "Hello, World!"}

    async def health(self) -> dict:
        return {"status": "healthy"}
