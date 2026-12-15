from __future__ import annotations  # Permet les annotations de types en avant-référence (Python < 3.11)

import base64  # Encodage base64 requis pour envoyer des images à /api/generate
import shutil  # Pour trouver l'exécutable "ollama" dans le PATH
import socket  # Pour tester rapidement si un port TCP est ouvert
import subprocess  # Pour lancer "ollama serve"
import time  # Pour boucler avec un timeout lors du démarrage serveur
from dataclasses import dataclass  # Modèles de données simples et typés
from pathlib import Path  # Manipulation robuste des chemins
from typing import Any, Dict, List, Mapping, Optional, Union  # Types

import httpx  # pour passer les requêtes en asynchrone

# ------------------------------
# Exceptions spécifiques (pédagogie + robustesse)
# ------------------------------


class OllamaError(RuntimeError):
    """Erreur générique pour les opérations Ollama."""


class OllamaConnectionError(OllamaError):
    """Le serveur Ollama est injoignable (connexion refusée, hôte inaccessible)."""


class OllamaTimeoutError(OllamaError):
    """Le serveur Ollama a accepté la requête mais n'a pas répondu dans le délai (timeout_s)."""


class OllamaHTTPError(OllamaError):
    """Le serveur Ollama a répondu avec un code d'erreur HTTP (4xx ou 5xx)."""

    def __init__(self, status_code: int, message: str) -> None:
        super().__init__(f"Ollama returned HTTP {status_code}: {message}")
        self.status_code = status_code
        self.message = message


class OllamaModelNotFoundError(OllamaHTTPError):
    """Le modèle demandé n'est pas installé sur le serveur Ollama (HTTP 404)."""


class OllamaResponseError(OllamaError):
    """Erreur lorsque la réponse HTTP/JSON d'Ollama est invalide ou inattendue."""


class OllamaTruncatedResponseError(OllamaError):
    """La réponse a été coupée avant la fin (done_reason = "length") : fenêtre de contexte ou num_predict atteint."""


class OllamaServerStartError(OllamaError):
    """Erreur lorsque le serveur Ollama ne démarre pas correctement."""


def _ollama_error_message(response: httpx.Response) -> str:
    """Return the "error" field of an Ollama error body, or the start of the raw text."""
    try:
        payload = response.json()
    except ValueError:
        return response.text[:200]
    if isinstance(payload, dict) and isinstance(payload.get("error"), str):
        return payload["error"]
    return response.text[:200]


# ------------------------------
# Dataclasses pour structurer les réponses (lisible + typé)
# ------------------------------


@dataclass(frozen=True, slots=True)
class OllamaModelDetails:
    """Détails d'un modèle, tels que renvoyés dans /api/tags."""

    format: Optional[str] = None
    family: Optional[str] = None
    families: Optional[List[str]] = None
    parameter_size: Optional[str] = None
    quantization_level: Optional[str] = None


@dataclass(frozen=True, slots=True)
class OllamaModelInfo:
    """Informations de base sur un modèle installé (issu de /api/tags)."""

    name: str
    modified_at: Optional[str] = None
    size: Optional[int] = None
    digest: Optional[str] = None
    details: Optional[OllamaModelDetails] = None


@dataclass(frozen=True, slots=True)
class OllamaGenerateResult:
    """Résultat simplifié de /api/generate en mode stream=false."""

    response: str
    model: Optional[str] = None
    done: Optional[bool] = None
    total_duration: Optional[int] = None  # ns (souvent)
    load_duration: Optional[int] = None
    prompt_eval_count: Optional[int] = None
    eval_count: Optional[int] = None
    eval_duration: Optional[int] = None  # ns : temps passé à générer les tokens de la réponse
    thinking: Optional[str] = None  # raisonnement du modèle, seulement si think=True et le modèle le permet
    done_reason: Optional[str] = None  # "stop" (fin normale) ou "length" (coupée : contexte ou num_predict atteint)

    @property
    def tokens_per_second(self) -> Optional[float]:
        """Calcule le nombre de tokens générés par seconde, si possible."""
        if self.eval_count is not None and self.eval_duration is not None and self.eval_duration != 0:
            return self.eval_count / (self.eval_duration / 1_000_000_000)  # convert ns to s
        return None


def _generate_result(response_text: str, payload: Mapping[str, Any]) -> OllamaGenerateResult:
    """Build the result of /api/generate (text or image), keeping each field only if it has the expected type."""

    def typed(key: str, expected: type) -> Any:
        value = payload.get(key)
        # bool is a subclass of int: a boolean must not pass as a count or a duration
        if isinstance(value, bool) and expected is not bool:
            return None
        return value if isinstance(value, expected) else None

    return OllamaGenerateResult(
        response=response_text,
        model=typed("model", str),
        done=typed("done", bool),
        total_duration=typed("total_duration", int),
        load_duration=typed("load_duration", int),
        prompt_eval_count=typed("prompt_eval_count", int),
        eval_count=typed("eval_count", int),
        eval_duration=typed("eval_duration", int),
        thinking=typed("thinking", str),
        done_reason=typed("done_reason", str),
    )


# ------------------------------
# Wrapper principal
# ------------------------------


class OllamaWrapper:
    """
    Wrapper Python (simple, robuste, typé) autour de l'API HTTP d'Ollama.

    Base URL par défaut : xxxx
    Endpoints utilisés :
      - GET  /api/version       (vérifier serveur)
      - GET  /api/tags          (liste des modèles installés)
      - POST /api/generate      (génération texte + multimodal via images base64)
    La doc officielle liste aussi d'autres endpoints (chat, pull, delete, etc.). :contentReference[oaicite:2]{index=2}
    """

    # Constructeur : on fixe l'hôte/timeout et on prépare des valeurs par défaut.
    def __init__(
        self,
        # base_url: str = "http://10.22.28.190:11434",
        base_url: str = "http://10.22.28.190:11434",
        timeout_s: float = 60.0,
    ) -> None:
        self._base_url: str = base_url.rstrip("/")  # Normalise : pas de "/" final
        self._timeout_s: float = timeout_s  # Timeout réseau pour les requêtes HTTP

    # --------------------------
    # Méthodes "système"
    # --------------------------

    async def is_server_running(self) -> bool:
        """
        Retourne True si le serveur Ollama répond.

        Stratégie : on essaie GET /api/version (léger et dédié à ça).
        """
        try:
            _ = await self.get_version()  # Appel dédié à la version
            return True  # Si pas d'exception : serveur OK
        except OllamaConnectionError:
            return False  # Pas de serveur (ou port inaccessible)
        except OllamaResponseError:
            # Serveur répond mais réponse inattendue : on considère "running"
            return True

    def start_server(
        self,
        *,
        wait: bool = True,
        wait_timeout_s: float = 10.0,
        extra_env: Optional[Mapping[str, str]] = None,
    ) -> subprocess.Popen[bytes]:
        """
        Lance `ollama serve` via subprocess.

        Args:
            wait: si True, attend que le port réponde avant de rendre la main.
            wait_timeout_s: durée max d'attente si wait=True.
            extra_env: variables d'environnement supplémentaires (optionnel).

        Returns:
            Un objet Popen (process serveur).

        Raises:
            OllamaServerStartError: si ollama n'est pas trouvé ou ne démarre pas.
        """
        # Vérifie que l'exécutable "ollama" est présent dans le PATH.
        ollama_path: Optional[str] = shutil.which("ollama")
        if ollama_path is None:
            raise OllamaServerStartError("Exécutable 'ollama' introuvable. Installe Ollama et/ou ajoute-le au PATH.")

        # Prépare l'environnement du processus.
        env: Dict[str, str] = dict(**(extra_env or {}))  # Copie défensive
        # Note : on laisse le reste de l'environnement hérité du parent (comportement standard).

        # Lance le serveur : stdout/stderr sont capturés pour debug/enseignement.
        process: subprocess.Popen[bytes] = subprocess.Popen(
            [ollama_path, "serve"],  # Commande
            stdout=subprocess.PIPE,  # Capture stdout
            stderr=subprocess.PIPE,  # Capture stderr
            env={**dict(**subprocess.os.environ), **env},  # Hérite + ajoute
        )

        # Si on ne veut pas attendre, on rend immédiatement la main.
        if not wait:
            return process

        # Attend que le serveur soit accessible, avec timeout.
        deadline: float = time.time() + wait_timeout_s
        while time.time() < deadline:
            if self._is_port_open():
                return process  # Serveur accessible : OK
            # Vérifie si le process est mort prématurément.
            if process.poll() is not None:
                # Process terminé -> on récupère stderr pour diagnostic.
                stderr: bytes = process.stderr.read() if process.stderr else b""
                raise OllamaServerStartError(f"Le serveur Ollama s'est arrêté pendant le démarrage.\nstderr:\n{stderr.decode(errors='replace')}")
            time.sleep(0.1)  # Petite attente avant de retester

        # Timeout : serveur non accessible à temps.
        raise OllamaServerStartError(f"Le serveur Ollama ne répond pas après {wait_timeout_s:.1f}s.")

    def _is_port_open(self) -> bool:
        """
        Test rapide TCP du port du base_url (sans HTTP).

        Utile pour savoir si quelque chose écoute déjà, sans dépendre d'une réponse JSON.
        """
        host, port = self._parse_host_port()  # Extrait hôte/port de base_url
        try:
            with socket.create_connection((host, port), timeout=0.25):
                return True
        except OSError:
            return False

    def _parse_host_port(self) -> tuple[str, int]:
        """Parse très simple de base_url -> (host, port)."""
        # On gère uniquement le cas standard http://host:port
        # (pédagogiquement : clair ; production : on pourrait utiliser urllib.parse).
        url: str = self._base_url
        if url.startswith("http://"):
            url = url[len("http://") :]
        elif url.startswith("https://"):
            url = url[len("https://") :]
        # Si pas de port explicite, Ollama utilise 11434.
        if ":" in url:
            host, port_str = url.split(":", 1)
            return host, int(port_str)
        return url, 11434

    # --------------------------
    # Endpoints "information"
    # --------------------------

    async def get_version(self) -> str:
        """
        Retourne la version du serveur Ollama via GET /api/version. :contentReference[oaicite:3]{index=3}
        """
        payload = await self._http_request_json("GET", "/api/version", body=None)
        # La doc renvoie typiquement { "version": "x.y.z" }.
        version = payload.get("version")
        if not isinstance(version, str):
            raise OllamaResponseError(f"Réponse /api/version inattendue: {payload!r}")
        return version

    async def list_models(self) -> List[OllamaModelInfo]:
        """
        Liste les modèles installés via GET /api/tags. :contentReference[oaicite:4]{index=4}
        """
        payload = await self._http_request_json("GET", "/api/tags", body=None)
        raw_models = payload.get("models")
        if not isinstance(raw_models, list):
            raise OllamaResponseError(f"Réponse /api/tags inattendue: {payload!r}")

        models: List[OllamaModelInfo] = []
        for item in raw_models:
            # Chaque entrée doit être un dict.
            if not isinstance(item, dict):
                continue

            name = item.get("name")
            if not isinstance(name, str):
                continue

            # Détails optionnels.
            raw_details = item.get("details")
            details: Optional[OllamaModelDetails] = None
            if isinstance(raw_details, dict):
                details = OllamaModelDetails(
                    format=raw_details.get("format") if isinstance(raw_details.get("format"), str) else None,
                    family=raw_details.get("family") if isinstance(raw_details.get("family"), str) else None,
                    families=raw_details.get("families") if isinstance(raw_details.get("families"), list) else None,
                    parameter_size=raw_details.get("parameter_size") if isinstance(raw_details.get("parameter_size"), str) else None,
                    quantization_level=raw_details.get("quantization_level") if isinstance(raw_details.get("quantization_level"), str) else None,
                )

            models.append(
                OllamaModelInfo(
                    name=name,
                    modified_at=item.get("modified_at") if isinstance(item.get("modified_at"), str) else None,
                    size=item.get("size") if isinstance(item.get("size"), int) else None,
                    digest=item.get("digest") if isinstance(item.get("digest"), str) else None,
                    details=details,
                )
            )

        return models

    # --------------------------
    # Génération
    # --------------------------

    async def generate_text(
        self,
        *,
        model: str,
        prompt: str,
        system: Optional[str] = None,
        options: Optional[Mapping[str, Any]] = None,
        think: Optional[bool] = None,
    ) -> OllamaGenerateResult:
        """
        Appelle POST /api/generate en texte seul (stream=false). :contentReference[oaicite:5]{index=5}

        Args:
            model: nom du modèle (ex: "llama3", "mistral", etc.)
            prompt: le prompt utilisateur
            system: message système (optionnel, dépend des modèles/versions)
            options: paramètres avancés Ollama (température, top_p, seed, etc.)
            think: mode thinking (raisonnement avant la réponse) ; None = non envoyé, défaut du modèle

        Returns:
            OllamaGenerateResult : réponse texte + quelques métriques si présentes.
        """
        body: Dict[str, Any] = {
            "model": model,  # Modèle ciblé
            "prompt": prompt,  # Prompt texte
            "stream": False,  # On veut une réponse complète en une fois
        }

        # Ajoute le système si fourni.
        if system is not None:
            body["system"] = system

        # Ajoute les options avancées si fournies.
        if options is not None:
            body["options"] = dict(options)

        # Mode thinking : envoyé seulement s'il est choisi (un modèle sans thinking refuse think=True, HTTP 400).
        if think is not None:
            body["think"] = think

        payload = await self._http_request_json("POST", "/api/generate", body=body)

        # Extrait la réponse principale.
        response_text = payload.get("response")
        if not isinstance(response_text, str):
            raise OllamaResponseError(f"Réponse /api/generate inattendue: {payload!r}")

        return _generate_result(response_text, payload)

    async def generate_with_image(
        self,
        *,
        model: str,
        prompt: str,
        image: Union[str, Path, bytes],
        image_mime_hint: Optional[str] = None,
        system: Optional[str] = None,
        options: Optional[Mapping[str, Any]] = None,
        format: Optional[Union[str, Mapping[str, Any]]] = None,
        think: Optional[bool] = None,
    ) -> OllamaGenerateResult:
        """
        Appelle POST /api/generate avec une image (multimodal).
        Ollama attend une liste "images" contenant des chaînes base64. :contentReference[oaicite:6]{index=6}

        Args:
            model: modèle vision (ex: "llava", "qwen2.5-vl", etc.)
            prompt: instruction texte
            image: chemin (str/Path) ou bytes de l'image
            image_mime_hint: non requis par Ollama, mais utile si tu veux tracer/enseigner
            system: message système optionnel
            options: options de génération
            format: "json" ou un JSON schema qui contraint la réponse (structured output)
            think: mode thinking (raisonnement avant la réponse) ; None = non envoyé, défaut du modèle

        Returns:
            OllamaGenerateResult
        """
        # Convertit l'image en bytes.
        image_bytes: bytes
        if isinstance(image, (str, Path)):
            image_path = Path(image)  # Normalise en Path
            image_bytes = image_path.read_bytes()  # Lit le fichier
        elif isinstance(image, (bytes, bytearray)):
            image_bytes = bytes(image)  # Normalise en bytes
        else:
            raise TypeError("image doit être un chemin (str/Path) ou des bytes.")

        # Encode en base64 (ASCII) comme attendu par l'API.
        image_b64: str = base64.b64encode(image_bytes).decode("ascii")

        body: Dict[str, Any] = {
            "model": model,  # Modèle multimodal
            "prompt": prompt,  # Prompt
            "images": [image_b64],  # Liste base64 (même pour une seule image)
            "stream": False,  # Réponse complète
        }

        # Ajoute le système si fourni.
        if system is not None:
            body["system"] = system

        # Ajoute les options avancées si fournies.
        if options is not None:
            body["options"] = dict(options)

        # Contraint la sortie au JSON schema fourni (structured output).
        if format is not None:
            body["format"] = format

        # Mode thinking : envoyé seulement s'il est choisi (un modèle sans thinking refuse think=True, HTTP 400).
        if think is not None:
            body["think"] = think

        # (Optionnel) on peut conserver un hint MIME à des fins de debug, sans l'envoyer.
        _ = image_mime_hint  # Evite un "unused var" si tu montres aux étudiants

        payload = await self._http_request_json("POST", "/api/generate", body=body)

        response_text = payload.get("response")
        if not isinstance(response_text, str):
            raise OllamaResponseError(f"Réponse /api/generate (image) inattendue: {payload!r}")

        return _generate_result(response_text, payload)

    # --------------------------
    # Bonus : embeddings (optionnel pour ton cours)
    # --------------------------

    async def embed(
        self,
        *,
        model: str,
        text: str,
    ) -> List[float]:
        """
        Génère un embedding.

        Note doc : l'endpoint "Generate Embedding" a été supersédé par /api/embed
        (selon docs/api.md). :contentReference[oaicite:7]{index=7}
        """
        body: Dict[str, Any] = {"model": model, "input": text}
        payload = await self._http_request_json("POST", "/api/embed", body=body)

        # Selon versions, la forme peut varier ; on vise un cas courant : {"embeddings":[[...]]} ou {"embedding":[...]}.
        if isinstance(payload.get("embedding"), list):
            emb = payload["embedding"]
            if all(isinstance(x, (int, float)) for x in emb):
                return [float(x) for x in emb]

        if isinstance(payload.get("embeddings"), list) and payload["embeddings"]:
            first = payload["embeddings"][0]
            if isinstance(first, list) and all(isinstance(x, (int, float)) for x in first):
                return [float(x) for x in first]

        raise OllamaResponseError(f"Réponse /api/embed inattendue: {payload!r}")

    # --------------------------
    # Couche HTTP (sans dépendance externe)
    # --------------------------

    async def _http_request_json(
        self,
        method: str,
        path: str,
        *,
        body: Optional[Mapping[str, Any]],
    ) -> Dict[str, Any]:
        """
        Exécute une requête HTTP asynchrone et retourne un dict JSON.

        On utilise urllib (stdlib) pour éviter une dépendance à requests/httpx dans un contexte étudiant.
        """
        # Import local pour ne pas polluer le namespace global et montrer le principe.

        # Construit l'URL complète.
        url = f"{self._base_url}/{path.lstrip('/')}"

        # Prépare les headers.
        headers: Dict[str, str] = {
            "Accept": "application/json",  # On attend du JSON
            "Content-Type": "application/json",  # Si body présent
        }

        try:
            # Exécute la requête avec timeout.
            async with httpx.AsyncClient(timeout=self._timeout_s) as client:
                response = await client.request(
                    method=method.upper(),
                    url=url,
                    headers=headers,
                    json=dict(body) if body is not None else None,
                )

            response.raise_for_status()

        except httpx.HTTPStatusError as e:
            # Ollama answered, but with an error code: keep its status and its own message
            message = _ollama_error_message(e.response)
            if e.response.status_code == 404:
                raise OllamaModelNotFoundError(404, message) from e
            raise OllamaHTTPError(e.response.status_code, message) from e
        except (httpx.ConnectError, httpx.ConnectTimeout) as e:
            # nobody answered: connection refused, or unreachable host (e.g. outside the IUT network)
            raise OllamaConnectionError(f"Impossible de joindre Ollama à {url}: {e}") from e
        except httpx.TimeoutException as e:
            # connected, but the answer did not come in time (read, write or pool timeout)
            raise OllamaTimeoutError(f"Ollama n'a pas répondu en {self._timeout_s} s à {url}") from e
        except httpx.RequestError as e:
            # any other network failure (connection closed during the request, etc.)
            raise OllamaConnectionError(f"Erreur réseau avec Ollama à {url}: {e}") from e

        # Parse JSON.
        try:
            payload = response.json()
        except ValueError as e:
            raise OllamaResponseError(f"Réponse non-JSON depuis {url}: {response.text[:200]!r}") from e

        # On attend un dict JSON.
        if not isinstance(payload, dict):
            raise OllamaResponseError(f"JSON inattendu depuis {url}: {payload!r}")

        return payload


# ------------------------------
# Exemple d'utilisation (utile en TD)
# ------------------------------

if __name__ == "__main__":
    client = OllamaWrapper()

    print("Server running?", client.is_server_running())

    if client.is_server_running():
        print("Version:", client.get_version())
        print("Models:", [m.name for m in client.list_models()])

        # r = client.generate_text(model="gemma2:latest", prompt="Donne-moi une définition courte de l'IA.")
        # print("Generate:", r.response)
