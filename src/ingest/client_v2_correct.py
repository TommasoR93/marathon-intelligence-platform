from __future__ import annotations #this makes Python treat type annotations  more flexible (mostrly a typing convenience)
import logging
import threading
import time #to use monotonic instead of time.time because it is designed for measuring elapsed time
from dataclasses import  dataclass 
from typing import Mapping, Protocol, Sequence
import requests
from requests import Response
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

logger = logging.getLogger(__name__)

#1. Exceptions

class PubMedError(Exception):
    """Base exception for all PubMed client errors."""

class PubMedTransportError(PubMedError):
    """Raised when the HTTP transport fails."""

class PubMedTimeoutError(PubMedTransportError):
    """Raised when an HTTP request times out."""

class PubMedHTTPError(PubMedTransportError):
    """Raised when PubMed returns an unsuccessful HTTP response."""

    def __init__(self, status_code: int, message: str) -> None:
        super().__init__(message)
        self.status_code = status_code
        
class PubMedValidationError(PubMedError):
    """Raised when a caller supplies invalid arguments."""

#1. Configuration. This is talking to PubMed
@dataclass(frozen=True)
class PubMedConfig:
    api_key: str | None = None
    base_url: str = (
        "https://eutils.ncbi.nlm.nih.gov/entrez/eutils"
    )
    request_interval: float = 0.1
    connect_timeout: float = 5.0
    read_timeout: float = 30.0
    max_retries: int = 3
    backoff_factor: float = 1.0

    def __post_init__(self) -> None:
        if self.request_interval < 0:
            raise ValueError("request_interval cannot be negative")
        if self.connect_timeout <= 0:
            raise ValueError(
        "connect_timeout must be greater than zero"
        )
        if self.read_timeout <= 0:
            raise ValueError(
        "read_timeout must be greater than zero"
        )
        if self.max_retries < 0:
            raise ValueError(
        "max_retries cannot be negative"
        )
        if self.backoff_factor < 0:
            raise ValueError(
        "backoff_factor cannot be negative"
        )   

#3. Transport
class Transport(Protocol):
    """Abstraction over HTTP transport."""

def get(
    self,
    endpoint: str,
    params: Mapping[str, str | int],
) -> Response:
    """Perform a GET request."""
...

class RequestsTransport:
    """
    Production HTTP transport based on requests.Session.

    The Session is protected by a lock because it should not be assumed
    to be safely shared between concurrent callers.
    """

def __init__(self, config: PubMedConfig) -> None:
    self._config = config
    self._session = self._create_session()

    self._rate_limit_lock = threading.Lock()
    self._request_lock = threading.Lock()

    self._last_request_time = 0.0

def _create_session(self) -> requests.Session:
    """Create a requests Session with retry behavior."""

    retry = Retry(
    total=self._config.max_retries,
    connect=self._config.max_retries,
    read=self._config.max_retries,
    status=self._config.max_retries,
    backoff_factor=self._config.backoff_factor,
    allowed_methods=frozenset({"GET"}),
    status_forcelist=frozenset({
        429,
        500,
        502,
        503,
        504,
    }),
    respect_retry_after_header=True,
    raise_on_status=False,
    )

    adapter = HTTPAdapter(
    max_retries=retry,
    pool_connections=10,
    pool_maxsize=10,
    )

    session = requests.Session()

    session.mount("https://", adapter)
    session.mount("http://", adapter)

    return session

def _wait_for_rate_limit(self) -> None:
    """Enforce the minimum interval between requests."""

    with self._rate_limit_lock:
        now = time.monotonic()
        elapsed = now - self._last_request_time

        if elapsed < self._config.request_interval:
            time.sleep(
                self._config.request_interval - elapsed
            )

        self._last_request_time = time.monotonic()

def get(
    self,
    endpoint: str,
    params: Mapping[str, str | int],
    ) -> Response:
    """Perform a rate-limited GET request."""

    url = (
    f"{self._config.base_url.rstrip('/')}"
    f"/{endpoint}.fcgi"
    )

    self._wait_for_rate_limit()

    logger.info(
    "pubmed_request_started",
    extra={
    "endpoint": endpoint,
    "url": url,
    },
    )

    with self._request_lock:
        try:
            response = self._session.get(
                url,
                params=params,
                timeout=(
                self._config.connect_timeout,
                self._config.read_timeout,
            ),
        )

        except requests.Timeout as exc:
            logger.warning(
                "pubmed_request_timeout",
            extra={"endpoint": endpoint},
        )

            raise PubMedTimeoutError(
                f"PubMed request timed out: {endpoint}"
            ) from exc

        except requests.RequestException as exc:
            logger.exception(
                "pubmed_request_transport_error",
            extra={"endpoint": endpoint},
            )

            raise PubMedTransportError(
            f"PubMed request failed: {endpoint}"
            ) from exc

    if response.status_code >= 400:
        self._raise_http_error(
        endpoint,
        response,
        )

    logger.info(
    "pubmed_request_completed",
    extra={
    "endpoint": endpoint,
    "status_code": response.status_code,
    },
    )
    return response

@staticmethod
def _raise_http_error(
    endpoint: str,
    response: Response,
) -> None:
    """Convert an HTTP error into a domain exception."""

    logger.warning(
        "pubmed_http_error",
        extra={
            "endpoint": endpoint,
            "status_code": response.status_code,
        },
    )

    raise PubMedHTTPError(
        status_code=response.status_code,
        message=(
            f"PubMed endpoint '{endpoint}' returned "
            f"HTTP {response.status_code}"
        ),
    )

#Shared Service

class PubMedService:
    """
    Low-level PubMed service.

    Responsible only for making requests and adding common parameters.
    """

    def __init__(
        self,
        transport: Transport,
        config: PubMedConfig,
    ) -> None:
        self._transport = transport
        self._config = config

    def request(
        self,
        endpoint: str,
        params: Mapping[str, str | int],
    ) -> Response:
        """Execute a PubMed request."""

        return self._transport.get(
            endpoint,
            self._with_common_params(params),
        )

    def _with_common_params(
        self,
        params: Mapping[str, str | int],
    ) -> dict[str, str | int]:
        result = dict(params)

        if self._config.api_key:
            result["api_key"] = self._config.api_key

        return result

## Public ingestion clients
class ESearchClient:
    """PubMed ESearch ingestion client."""

    def __init__(
        self,
        service: PubMedService,
    ) -> None:
        self._service = service

    def esearch(
        self,
        query: str,
        retmax: int = 20,
    ) -> Response:
        """
        Execute ESearch and return the raw HTTP response.

        Parsing is deliberately handled elsewhere.
        """

        if not query.strip():
            raise PubMedValidationError(
                "query cannot be empty"
            )

        if retmax <= 0:
            raise PubMedValidationError(
                "retmax must be greater than zero"
            )

        params: dict[str, str | int] = {
            "db": "pubmed",
            "term": query,
            "retmode": "json",
            "retmax": retmax,
        }

        return self._service.request(
            "esearch",
            params,
        )


class EFetchClient:
    """PubMed EFetch ingestion client."""

    def __init__(
        self,
        service: PubMedService,
    ) -> None:
        self._service = service

    def efetch(
        self,
        pmids: Sequence[str],
    ) -> Response:
        """
        Fetch articles and return the raw HTTP response.

        Parsing is deliberately handled elsewhere.
        """

        if not pmids:
            raise PubMedValidationError(
                "pmids cannot be empty"
            )

        cleaned_pmids = [
            pmid.strip()
            for pmid in pmids
            if pmid.strip()
        ]

        if not cleaned_pmids:
            raise PubMedValidationError(
                "pmids cannot contain only empty values"
            )

        params: dict[str, str | int] = {
            "db": "pubmed",
            "id": ",".join(cleaned_pmids),
            "retmode": "xml",
        }

        return self._service.request(
            "efetch",
            params,
        )
#Factory
@dataclass(frozen=True)
class PubMedClients:
    """Application-facing PubMed ingestion clients."""

    search: ESearchClient
    fetch: EFetchClient


def create_pubmed_clients(
    config: PubMedConfig,
    transport: Transport | None = None,
) -> PubMedClients:
    """
    Construct the PubMed ingestion clients.

    A custom transport can be supplied by tests or applications.
    """

    actual_transport = transport or RequestsTransport(config)

    service = PubMedService(
        transport=actual_transport,
        config=config,
    )

    return PubMedClients(
        search=ESearchClient(service),
        fetch=EFetchClient(service),
    )