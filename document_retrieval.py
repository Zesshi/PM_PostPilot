import json
import os
from dataclasses import dataclass
from functools import lru_cache
from typing import Annotated, Any

from agent_framework import tool
from azure.core.credentials import AzureKeyCredential
from azure.identity import DefaultAzureCredential
from azure.search.documents import SearchClient


DEFAULT_INDEX_NAME = "postpilot-learning-materials"


def _read_env(name: str, default: str | None = None) -> str | None:
    value = os.getenv(name)
    if value is None:
        return default

    value = value.strip()
    if not value:
        return default
    if value.startswith("${") and value.endswith("}"):
        return default
    if value.startswith("<") and value.endswith(">"):
        return default

    return value


@dataclass(frozen=True)
class RetrievalProfile:
    name: str
    tool_name: str
    description: str
    not_found_message: str
    content_types: tuple[str, ...]
    file_extensions: tuple[str, ...]


THEORY_PROFILE = RetrievalProfile(
    name="theory",
    tool_name="search_theory_materials",
    description="Sucht relevante Chunks aus Theorieinputs und PPTX-Unterlagen.",
    not_found_message="INFO_NOT_FOUND: Die Theorie-Unterlagen enthalten keine Informationen zu diesem Thema.",
    content_types=(
        "application/vnd.openxmlformats-officedocument.presentationml.presentation",
        "application/vnd.ms-powerpoint",
    ),
    file_extensions=(".pptx", ".ppt"),
)


ASSIGNMENT_PROFILE = RetrievalProfile(
    name="assignments",
    tool_name="search_assignment_materials",
    description="Sucht relevante Chunks aus Arbeitsauftraegen, Uebungen und DOCX-Unterlagen.",
    not_found_message="INFO_NOT_FOUND: In den Arbeitsauftraegen wurde keine passende Aufgabe gefunden.",
    content_types=(
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        "application/msword",
    ),
    file_extensions=(".docx", ".doc"),
)


RETRIEVAL_PROFILES = {
    THEORY_PROFILE.name: THEORY_PROFILE,
    ASSIGNMENT_PROFILE.name: ASSIGNMENT_PROFILE,
}


@dataclass(frozen=True)
class SearchConfig:
    endpoint: str
    api_key: str | None
    index_name: str
    azure_files_share_name: str | None
    content_type_field: str
    content_field: str
    title_field: str
    source_field: str
    slide_field: str | None
    heading_field: str | None
    semantic_configuration_name: str | None
    filter_mode: str
    use_select: bool

    @classmethod
    def from_env(cls) -> "SearchConfig":
        endpoint = _read_env("POSTPILOT_SEARCH_ENDPOINT", "") or ""
        return cls(
            endpoint=endpoint,
            api_key=_read_env("POSTPILOT_SEARCH_API_KEY"),
            index_name=_read_env("POSTPILOT_SEARCH_INDEX_NAME", DEFAULT_INDEX_NAME) or DEFAULT_INDEX_NAME,
            azure_files_share_name=_read_env("POSTPILOT_AZURE_FILES_SHARE_NAME"),
            content_type_field=_read_env("POSTPILOT_SEARCH_CONTENT_TYPE_FIELD", "content_type") or "content_type",
            content_field=_read_env("POSTPILOT_SEARCH_CONTENT_FIELD", "chunk") or "chunk",
            title_field=_read_env("POSTPILOT_SEARCH_TITLE_FIELD", "title") or "title",
            source_field=_read_env("POSTPILOT_SEARCH_SOURCE_FIELD", "storage_path") or "storage_path",
            slide_field=_read_env("POSTPILOT_SEARCH_SLIDE_FIELD"),
            heading_field=_read_env("POSTPILOT_SEARCH_HEADING_FIELD"),
            semantic_configuration_name=_read_env("POSTPILOT_SEARCH_SEMANTIC_CONFIGURATION_NAME"),
            filter_mode=_read_env("POSTPILOT_SEARCH_FILTER_MODE", "searchable_path") or "searchable_path",
            use_select=(_read_env("POSTPILOT_SEARCH_USE_SELECT", "") or "").lower() in {"1", "true", "yes"},
        )


@lru_cache(maxsize=1)
def get_search_client() -> SearchClient | None:
    config = SearchConfig.from_env()
    if not config.endpoint:
        return None

    return SearchClient(
        endpoint=config.endpoint,
        index_name=config.index_name,
        credential=AzureKeyCredential(config.api_key) if config.api_key else DefaultAzureCredential(),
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
        "content_type": _first_present(document, config.content_type_field, "metadata_content_type"),
        "slide_number": _first_present(document, *(field for field in (config.slide_field, "slide", "page_number") if field)),
        "heading": _first_present(document, *(field for field in (config.heading_field, "section", "chapter") if field)),
        "score": document.get("@search.score"),
    }


def _build_content_type_filter(config: SearchConfig, profile: RetrievalProfile) -> str:
    return " or ".join(
        f"{config.content_type_field} eq '{_escape_odata_string(content_type)}'"
        for content_type in profile.content_types
    )


def _build_searchable_path_filter(config: SearchConfig, profile: RetrievalProfile) -> str:
    terms = [extension.lstrip(".") for extension in profile.file_extensions]
    return " or ".join(
        f"search.ismatch('{_escape_odata_string(term)}', '{_escape_odata_string(config.source_field)}')"
        for term in terms
    )


def _build_filter(config: SearchConfig, profile: RetrievalProfile) -> str | None:
    if config.filter_mode == "none":
        return None
    if config.filter_mode == "content_type":
        return _build_content_type_filter(config, profile)
    return _build_searchable_path_filter(config, profile)


def _select_fields(config: SearchConfig) -> list[str]:
    return [
        field
        for field in [
        config.content_field,
        config.title_field,
        config.source_field,
        config.content_type_field,
        config.slide_field,
        config.heading_field,
    ]
        if field
    ]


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
                    "POSTPILOT_SEARCH_API_KEY or Search Index Data Reader RBAC",
                ],
            },
            ensure_ascii=True,
            indent=2,
        )

    top = max(1, min(top, 10))
    filter_expression = _build_filter(config, profile)
    search_kwargs: dict[str, Any] = {
        "search_text": query,
        "top": top,
        "include_total_count": False,
    }

    if filter_expression:
        search_kwargs["filter"] = filter_expression
    if config.use_select:
        search_kwargs["select"] = _select_fields(config)

    if config.semantic_configuration_name:
        search_kwargs["query_type"] = "semantic"
        search_kwargs["semantic_configuration_name"] = config.semantic_configuration_name

    try:
        results = client.search(**search_kwargs)
        documents = [_format_result(dict(result), config) for result in results]
    except Exception as exc:
        return json.dumps(
            {
                "status": "retrieval_error",
                "message": str(exc),
                "index_name": config.index_name,
                "profile": profile.name,
                "filter": filter_expression,
                "filter_mode": config.filter_mode,
                "auth_mode": "api_key" if config.api_key else "default_azure_credential",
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
                "profile": profile.name,
                "content_types": profile.content_types,
                "file_extensions": profile.file_extensions,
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
            "profile": profile.name,
            "content_types": profile.content_types,
            "file_extensions": profile.file_extensions,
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
