import json
import os
from dataclasses import dataclass
from functools import lru_cache
from typing import Annotated, Any

from agent_framework import tool
from azure.identity import DefaultAzureCredential
from azure.search.documents import SearchClient


DEFAULT_INDEX_NAME = "postpilot-learning-materials"


@dataclass(frozen=True)
class RetrievalProfile:
    name: str
    document_type: str
    tool_name: str
    description: str
    not_found_message: str


THEORY_PROFILE = RetrievalProfile(
    name="theory",
    document_type="theory",
    tool_name="search_theory_materials",
    description="Sucht relevante Chunks aus Theorieinputs und PPTX-Unterlagen.",
    not_found_message="INFO_NOT_FOUND: Die Theorie-Unterlagen enthalten keine Informationen zu diesem Thema.",
)


ASSIGNMENT_PROFILE = RetrievalProfile(
    name="assignments",
    document_type="assignment",
    tool_name="search_assignment_materials",
    description="Sucht relevante Chunks aus Arbeitsauftraegen, Uebungen und DOCX-Unterlagen.",
    not_found_message="INFO_NOT_FOUND: In den Arbeitsauftraegen wurde keine passende Aufgabe gefunden.",
)


RETRIEVAL_PROFILES = {
    THEORY_PROFILE.name: THEORY_PROFILE,
    ASSIGNMENT_PROFILE.name: ASSIGNMENT_PROFILE,
}


@dataclass(frozen=True)
class SearchConfig:
    endpoint: str
    index_name: str
    azure_files_share_name: str | None
    document_type_field: str
    content_field: str
    title_field: str
    source_field: str
    slide_field: str
    heading_field: str

    @classmethod
    def from_env(cls) -> "SearchConfig":
        endpoint = os.getenv("POSTPILOT_SEARCH_ENDPOINT", "").strip()
        return cls(
            endpoint=endpoint,
            index_name=os.getenv("POSTPILOT_SEARCH_INDEX_NAME", DEFAULT_INDEX_NAME).strip() or DEFAULT_INDEX_NAME,
            azure_files_share_name=os.getenv("POSTPILOT_AZURE_FILES_SHARE_NAME", "").strip() or None,
            document_type_field=os.getenv("POSTPILOT_SEARCH_DOCUMENT_TYPE_FIELD", "document_type").strip()
            or "document_type",
            content_field=os.getenv("POSTPILOT_SEARCH_CONTENT_FIELD", "content").strip() or "content",
            title_field=os.getenv("POSTPILOT_SEARCH_TITLE_FIELD", "file_name").strip() or "file_name",
            source_field=os.getenv("POSTPILOT_SEARCH_SOURCE_FIELD", "source_path").strip() or "source_path",
            slide_field=os.getenv("POSTPILOT_SEARCH_SLIDE_FIELD", "slide_number").strip() or "slide_number",
            heading_field=os.getenv("POSTPILOT_SEARCH_HEADING_FIELD", "heading").strip() or "heading",
        )


@lru_cache(maxsize=1)
def get_search_client() -> SearchClient | None:
    config = SearchConfig.from_env()
    if not config.endpoint:
        return None

    return SearchClient(
        endpoint=config.endpoint,
        index_name=config.index_name,
        credential=DefaultAzureCredential(),
    )


def _escape_odata_string(value: str) -> str:
    return value.replace("'", "''")


def _first_present(document: dict[str, Any], *field_names: str) -> Any:
    for field_name in field_names:
        if field_name in document and document[field_name] not in (None, ""):
            return document[field_name]
    return None


def _format_result(document: dict[str, Any], config: SearchConfig) -> dict[str, Any]:
    return {
        "content": _first_present(document, config.content_field, "chunk", "text", "page_content"),
        "file_name": _first_present(document, config.title_field, "title", "metadata_storage_name"),
        "source_path": _first_present(document, config.source_field, "url", "metadata_storage_path"),
        "slide_number": _first_present(document, config.slide_field, "slide", "page_number"),
        "heading": _first_present(document, config.heading_field, "section", "chapter"),
        "score": document.get("@search.score"),
    }


def search_learning_materials(query: str, profile: RetrievalProfile, top: int = 5) -> str:
    config = SearchConfig.from_env()
    client = get_search_client()

    if client is None:
        return json.dumps(
            {
                "status": "configuration_error",
                "message": (
                    "POSTPILOT_SEARCH_ENDPOINT ist nicht gesetzt. "
                    "Lege den Azure AI Search Endpoint als Env Var ab."
                ),
                "expected_env": [
                    "POSTPILOT_SEARCH_ENDPOINT",
                    "POSTPILOT_SEARCH_INDEX_NAME",
                    "POSTPILOT_AZURE_FILES_SHARE_NAME",
                ],
            },
            ensure_ascii=True,
            indent=2,
        )

    top = max(1, min(top, 10))
    filter_expression = f"{config.document_type_field} eq '{_escape_odata_string(profile.document_type)}'"

    try:
        results = client.search(
            search_text=query,
            filter=filter_expression,
            top=top,
            include_total_count=False,
        )
        documents = [_format_result(dict(result), config) for result in results]
    except Exception as exc:
        return json.dumps(
            {
                "status": "retrieval_error",
                "message": str(exc),
                "index_name": config.index_name,
                "document_type": profile.document_type,
            },
            ensure_ascii=True,
            indent=2,
        )

    documents = [document for document in documents if document.get("content")]

    if not documents:
        return json.dumps(
            {
                "status": "not_found",
                "message": profile.not_found_message,
                "index_name": config.index_name,
                "document_type": profile.document_type,
                "azure_files_share_name": config.azure_files_share_name,
                "results": [],
            },
            ensure_ascii=True,
            indent=2,
        )

    return json.dumps(
        {
            "status": "ok",
            "index_name": config.index_name,
            "document_type": profile.document_type,
            "azure_files_share_name": config.azure_files_share_name,
            "results": documents,
        },
        ensure_ascii=True,
        indent=2,
    )


def make_learning_material_search_tool(profile: RetrievalProfile):
    @tool(
        name=profile.tool_name,
        description=profile.description,
        approval_mode="never_require",
    )
    def search_materials(
        query: Annotated[str, "Die fachliche Suchfrage des Lernenden oder des Orchestrators."],
        top: Annotated[int, "Maximale Anzahl Treffer, normalerweise 3 bis 5."] = 5,
    ) -> str:
        return search_learning_materials(query=query, profile=profile, top=top)

    return search_materials
