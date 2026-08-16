"""
pubmed_parser.py

PubMed parsing and normalization layer.

Responsibilities:
- Parse JSON/XML responses
- Validate response structure
- Extract relevant fields
- Normalize PubMed-specific structures
- Produce application/domain models

This module does NOT perform HTTP requests.
"""

from __future__ import annotations

import json
import logging
import xml.etree.ElementTree as ET

from dataclasses import dataclass

from requests import Response


logger = logging.getLogger(__name__)


# ============================================================================
# Exceptions
# ============================================================================


class PubMedParseError(Exception):
    """Raised when a PubMed response cannot be parsed."""


class PubMedResponseError(Exception):
    """Raised when a PubMed response has an invalid structure."""


# ============================================================================
# Domain models
# ============================================================================


@dataclass(frozen=True)
class SearchResult:
    """Normalized result returned by PubMed ESearch."""

    pmids: tuple[str, ...]
    count: int


@dataclass(frozen=True)
class Article:
    """Normalized PubMed article."""

    pmid: str
    title: str | None
    abstract: str | None


# ============================================================================
# ESearch parser
# ============================================================================


class ESearchParser:
    """Parse and normalize PubMed ESearch responses."""

    def parse(
        self,
        response: Response,
    ) -> SearchResult:
        try:
            data = response.json()

        except (ValueError, json.JSONDecodeError) as exc:
            raise PubMedParseError(
                "Invalid JSON returned by ESearch"
            ) from exc

        try:
            result = data["esearchresult"]
            ids = result["idlist"]
            count = int(result["count"])

        except (KeyError, TypeError, ValueError) as exc:
            raise PubMedResponseError(
                "Unexpected ESearch response structure"
            ) from exc

        if not isinstance(ids, list):
            raise PubMedResponseError(
                "ESearch idlist is not a list"
            )

        return SearchResult(
            pmids=tuple(
                str(pmid)
                for pmid in ids
            ),
            count=count,
        )


# ============================================================================
# EFetch parser
# ============================================================================


class EFetchParser:
    """Parse and normalize PubMed EFetch XML responses."""

    def parse(
        self,
        response: Response,
    ) -> list[Article]:

        try:
            root = ET.fromstring(response.text)

        except ET.ParseError as exc:
            raise PubMedParseError(
                "Invalid XML returned by EFetch"
            ) from exc

        articles: list[Article] = []

        for article in root.findall(
            ".//PubmedArticle"
        ):
            pmid = self._find_text(
                article,
                ".//MedlineCitation/PMID",
            )

            if not pmid:
                logger.warning(
                    "pubmed_article_missing_pmid"
                )
                continue

            title = self._extract_article_title(
                article
            )

            abstract = self._extract_abstract(
                article
            )

            articles.append(
                Article(
                    pmid=pmid,
                    title=title,
                    abstract=abstract,
                )
            )

        return articles

    @staticmethod
    def _find_text(
        element: ET.Element,
        path: str,
    ) -> str | None:

        child = element.find(path)

        if child is None:
            return None

        text = "".join(
            child.itertext()
        ).strip()

        return text or None

    @classmethod
    def _extract_article_title(
        cls,
        article: ET.Element,
    ) -> str | None:

        return cls._find_text(
            article,
            ".//Article/ArticleTitle",
        )

    @staticmethod
    def _extract_abstract(
        article: ET.Element,
    ) -> str | None:

        abstract = article.find(
            ".//Article/Abstract"
        )

        if abstract is None:
            return None

        parts: list[str] = []

        for abstract_text in abstract.findall(
            "AbstractText"
        ):
            text = "".join(
                abstract_text.itertext()
            ).strip()

            if not text:
                continue

            label = abstract_text.attrib.get(
                "Label"
            )

            if label:
                parts.append(
                    f"{label}: {text}"
                )
            else:
                parts.append(text)

        return "\n\n".join(parts) or None