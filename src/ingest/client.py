"""
pubmed_client.py - client for interacting with the NCBI PubMed API.
PubMedClient provides shared HTTP including retry and rate_limit logics.
ESearchClient provides a list of PMIDs.
EFetchClient provides a list of articles to look up to a list of PMIDs.
"""
import time
import requests
from requests.adapters import HTTPAdapter
from urllib3 import Retry


class PubMedClient:

    BASE_URL = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils"
        
    def __init__(self, api_key: str, time_interval: float = 0.1) -> None:
        """Initialize the PubMedClient."""
        self.api_key = api_key 
        self.time_interval = time_interval
        self.last_request_time: float = 0 
        self.session = self.create_session()             

    @staticmethod
    def create_session() -> requests.Session:
        """Retry logic and session creation."""
        retry_strategy = Retry(
            total=3,
            backoff_factor=1,
            allowed_methods=["GET"],
            status_forcelist=[429, 500, 502, 503]
        )

        adapter = HTTPAdapter(max_retries=retry_strategy)
        session = requests.Session()
        session.mount("https://", adapter) 
        session.mount("http://", adapter)
        return session

    def rate_limit(self) -> None:
        """Rate limit logic configuration."""
        now = time.time()
        elapsed = now - self.last_request_time
        if elapsed < self.time_interval:
            time.sleep(self.time_interval - elapsed)
        self.last_request_time = time.time()

    def make_request(self, endpoint: str, params: dict[str, str | int]) -> requests.Response:
        """ Send a GET request to a PubMed endpoint."""
        self.rate_limit()
        url = f"{self.BASE_URL}/{endpoint}.fcgi"
        response = self.session.get(url, params=params)
        response.raise_for_status()
        return response
        
class ESearchClient(PubMedClient):

    def esearch(self, query: str, retmax: int = 20) -> list[str]:
        """Search PubMed and return matching PMIDs."""
        params = {
            "db": "pubmed",
            "term": query,
            "retmode": "json",
            "retmax": retmax,
            "api_key": self.api_key
            }

        response = self.make_request("esearch", params=params)
        data = response.json()
        return data["esearchresult"]["idlist"]
        
class EFetchClient(PubMedClient):

    def efetch(self, pmids: list[str]) -> str:
        """Fetch article data for a list of PMIDs."""
        params = {
            "db": "pubmed",
            "id": ",".join(pmids),
            "retmode": "xml",
            "api_key": self.api_key
        }

        response = self.make_request(
            "efetch",
            params
        )
        return response.text