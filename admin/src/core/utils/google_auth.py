"""Utilidad para verificación de ID tokens emitidos por Google Identity Services.

Utiliza google-auth con un transporte HTTP basado en la biblioteca estándar de Python (urllib),
sin requerir librerías HTTP externas adicionales (como requests o httpx).
"""

from typing import Any, Mapping
import urllib.error
import urllib.request

from google.auth import exceptions as google_auth_exceptions
from google.auth.transport import Request as GoogleAuthRequest, Response as GoogleAuthResponse
from google.oauth2 import id_token as google_id_token

from core.validators.email import normalize_email

_GOOGLE_ISSUERS = frozenset({"accounts.google.com", "https://accounts.google.com"})


class _UrllibResponse(GoogleAuthResponse):
    """Adaptador de respuesta HTTP para google-auth."""

    def __init__(self, status: int, headers: Mapping[str, str], data: bytes) -> None:
        """Guarda status, headers y cuerpo de la respuesta HTTP."""
        self._status = status
        self._headers = headers
        self._data = data

    @property
    def status(self) -> int:
        """Código de estado HTTP."""
        return self._status

    @property
    def headers(self) -> Mapping[str, str]:
        """Cabeceras de la respuesta."""
        return self._headers

    @property
    def data(self) -> bytes:
        """Cuerpo crudo de la respuesta."""
        return self._data


class _UrllibRequest(GoogleAuthRequest):
    """Transporte HTTP liviano basado en urllib.request sin dependencias externas."""

    def __call__(
        self,
        url: str,
        method: str = "GET",
        body: bytes | None = None,
        headers: Mapping[str, str] | None = None,
        timeout: float | None = None,
        **kwargs: object,
    ) -> GoogleAuthResponse:
        """Ejecuta el request HTTP y lo adapta a GoogleAuthResponse."""
        req = urllib.request.Request(
            url,
            data=body,
            headers=dict(headers or {}),
            method=method,
        )
        try:
            with urllib.request.urlopen(req, timeout=timeout or 10) as resp:
                return _UrllibResponse(
                    status=resp.status,
                    headers=dict(resp.headers.items()),
                    data=resp.read(),
                )
        except urllib.error.HTTPError as exc:
            return _UrllibResponse(
                status=exc.code,
                headers=dict(exc.headers.items()) if exc.headers else {},
                data=exc.read() if exc.fp else b"",
            )
        except Exception as exc:
            raise google_auth_exceptions.TransportError(str(exc)) from exc


def verify_google_id_token(token: str, client_id: str) -> dict[str, Any]:
    """Verifica criptográficamente un ID token de Google Identity Services.

    Valida firma con claves públicas de Google, expiración, emisor y audiencia (client_id).
    Devuelve el payload de claims verificado con el email normalizado, o lanza ValueError
    si el token es inválido o no verificado.
    """
    cleaned_client_id = (client_id or "").strip()
    cleaned_token = (token or "").strip()
    if not cleaned_client_id or not cleaned_token:
        raise ValueError("El client_id y el token de Google son obligatorios.")

    try:
        payload = google_id_token.verify_oauth2_token(
            cleaned_token,
            _UrllibRequest(),
            audience=cleaned_client_id,
        )
    except Exception as exc:
        raise ValueError(f"Token de Google inválido: {exc}") from exc

    issuer = payload.get("iss")
    email = payload.get("email")
    email_verified = payload.get("email_verified")
    is_verified = email_verified is True or str(email_verified).lower() == "true"

    if (
        issuer not in _GOOGLE_ISSUERS
        or not email
        or not isinstance(email, str)
        or not is_verified
    ):
        raise ValueError("El token de Google no contiene un emisor o email verificado válido.")

    payload["email"] = str(normalize_email(email))
    return payload

