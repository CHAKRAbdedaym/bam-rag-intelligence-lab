"""Erreurs Gemini publiques et diagnostics structurés sans contenu sensible."""

import logging
from dataclasses import asdict, dataclass

import httpx
import httpx2

DEFAULT_MODEL = "gemini-3.6-flash"
logger = logging.getLogger("bam.gemini")


class EmptyGenerationError(RuntimeError):
    pass


@dataclass(frozen=True)
class GenerationFailure:
    error: str
    error_code: str
    provider_http_status: int | None = None
    provider_status: str | None = None

    def event(self):
        return {k: v for k, v in asdict(self).items() if v is not None}


def generation_failure(exc: Exception) -> GenerationFailure:
    """Ne jamais transmettre str(exc), ses URL, sa clé ou son prompt au client/log."""
    code = getattr(exc, "code", None)
    code = code if isinstance(code, int) else None
    status = getattr(exc, "status", None)
    status = (
        status
        if status
        in {
            "INVALID_ARGUMENT",
            "UNAUTHENTICATED",
            "PERMISSION_DENIED",
            "NOT_FOUND",
            "RESOURCE_EXHAUSTED",
            "UNAVAILABLE",
            "DEADLINE_EXCEEDED",
            "INTERNAL",
        }
        else None
    )
    # Les raisons structurées distinguent notamment une clé invalide d'un argument invalide.
    details = getattr(exc, "details", None)
    if isinstance(details, dict):
        details = details.get("error", details).get("details", [])
    reasons = (
        {d.get("reason") for d in details if isinstance(d, dict)}
        if isinstance(details, list)
        else set()
    )
    if code == 401 or reasons & {"API_KEY_INVALID", "API_KEY_EXPIRED"}:
        name, message = (
            "GEMINI_AUTHENTICATION",
            "Clé Gemini invalide ou expirée. Corrigez GEMINI_API_KEY côté serveur.",
        )
    elif code == 403:
        name, message = (
            "GEMINI_PERMISSION_DENIED",
            "Accès Gemini refusé pour ce projet. Vérifiez les restrictions de la clé, les autorisations et la disponibilité dans votre région.",
        )
    elif code == 404:
        name, message = (
            "GEMINI_MODEL_UNAVAILABLE",
            "Le modèle Gemini configuré n’est pas accessible à ce projet ou a été retiré. Corrigez GEMINI_MODEL côté serveur ; la liste des modèles ne garantit pas l’accès à la génération.",
        )
    elif code == 429:
        name, message = (
            "GEMINI_QUOTA_EXHAUSTED",
            "Quota Gemini épuisé ou limite de requêtes atteinte. Consultez les limites de votre projet gratuit dans AI Studio et attendez leur réinitialisation. Aucune facturation n’est activée par l’application.",
        )
    elif code == 407 or isinstance(exc, (httpx.ProxyError, httpx2.ProxyError)):
        name, message = (
            "GEMINI_PROXY_ERROR",
            "Le proxy réseau refuse la connexion à Gemini. Vérifiez sa configuration côté serveur.",
        )
    elif code in {408, 504} or isinstance(
        exc, (httpx.TimeoutException, httpx2.TimeoutException, TimeoutError)
    ):
        name, message = (
            "GEMINI_TIMEOUT",
            "Gemini n’a pas répondu dans le délai prévu. Réessayez plus tard ; vérifiez aussi la connexion réseau du serveur.",
        )
    elif isinstance(exc, (httpx.TransportError, httpx2.TransportError)):
        name, message = (
            "GEMINI_NETWORK_ERROR",
            "Connexion à Gemini interrompue ou impossible (réseau, DNS ou certificat TLS). Vérifiez la connexion du serveur.",
        )
    elif code is not None and code >= 500:
        name, message = (
            "GEMINI_UNAVAILABLE",
            "Le service Gemini est temporairement indisponible. Réessayez plus tard.",
        )
    elif code == 400:
        name, message = (
            "GEMINI_INVALID_REQUEST",
            "Gemini a refusé les paramètres de génération. Vérifiez la compatibilité du modèle et de sa configuration côté serveur.",
        )
    elif isinstance(exc, EmptyGenerationError):
        name, message = (
            "GEMINI_EMPTY_RESPONSE",
            "Gemini n’a renvoyé aucun texte exploitable. La réponse peut être bloquée ou le budget de sortie insuffisant.",
        )
    else:
        name, message = (
            "GEMINI_STREAM_ERROR",
            "Le flux de génération Gemini a échoué. Consultez le diagnostic serveur avec le code d’erreur affiché.",
        )
    return GenerationFailure(message, name, code, status)


def report_generation_failure(exc: Exception) -> dict:
    failure = generation_failure(exc)
    logger.warning(
        "generation_failed code=%s provider_http=%s provider_status=%s exception_type=%s",
        failure.error_code,
        failure.provider_http_status,
        failure.provider_status,
        type(exc).__name__,
    )
    return failure.event()
