import json
import unittest
from unittest.mock import patch

import document_retrieval as retrieval


def make_config(**overrides):
    values = {
        "endpoint": "https://example.search.windows.net",
        "api_key": None,
        "index_name": "test-index",
        "azure_files_share_name": None,
        "content_type_field": "content_type",
        "content_field": "chunk",
        "title_field": "title",
        "source_field": "storage_path",
        "slide_field": None,
        "heading_field": None,
        "semantic_configuration_name": None,
        "filter_mode": "none",
        "use_select": True,
        "candidate_top": 50,
        "max_result_top": 5,
        "retrieval_mode": "semantic",
        "vector_field": "text_vector",
        "vector_k": 50,
        "vector_filter_mode": "preFilter",
        "filename_search_enabled": True,
        "excerpt_mode": "auto",
        "caption_highlight_enabled": False,
        "auto_semantic_configuration": True,
        "semantic_error_mode": "partial",
        "semantic_max_wait_ms": 1500,
    }
    values.update(overrides)
    return retrieval.SearchConfig(**values)


def make_metadata():
    string_field = retrieval.FieldCapabilities(
        searchable=True,
        filterable=False,
        retrievable=True,
        type_name="SearchFieldDataType.STRING",
    )
    return retrieval.IndexMetadata(
        fields={
            "chunk_id": string_field,
            "parent_id": string_field,
            "chunk": string_field,
            "title": string_field,
            "storage_path": retrieval.FieldCapabilities(
                searchable=True,
                filterable=False,
                retrievable=False,
                type_name="SearchFieldDataType.STRING",
            ),
            "content_type": retrieval.FieldCapabilities(
                searchable=True,
                filterable=False,
                retrievable=False,
                type_name="SearchFieldDataType.STRING",
            ),
            "text_vector": retrieval.FieldCapabilities(
                searchable=True,
                filterable=False,
                retrievable=True,
                type_name="Collection(Edm.Single)",
            ),
        },
        semantic_configurations=("semantic-config",),
        vector_fields=("text_vector",),
    )


class FakeSearchClient:
    def __init__(self, documents):
        self.documents = documents
        self.calls = []

    def search(self, **kwargs):
        self.calls.append(kwargs)
        return self.documents


class DocumentRetrievalTests(unittest.TestCase):
    def test_profile_allows_pdf_and_sql_materials(self):
        self.assertIn(".pdf", retrieval.ICT_CAMPUS_MATERIALS_PROFILE.file_extensions)
        self.assertIn(".sql", retrieval.ICT_CAMPUS_MATERIALS_PROFILE.file_extensions)
        self.assertIn("application/pdf", retrieval.ICT_CAMPUS_MATERIALS_PROFILE.content_types)

    def test_select_uses_only_retrievable_fields_and_excludes_vectors(self):
        config = make_config()
        metadata = make_metadata()

        kwargs = retrieval._build_search_kwargs(
            config,
            retrieval.ICT_CAMPUS_MATERIALS_PROFILE,
            "router",
            50,
            metadata,
        )

        self.assertEqual(kwargs["select"], ["chunk_id", "parent_id", "chunk", "title"])
        self.assertNotIn("text_vector", kwargs["select"])
        self.assertEqual(kwargs["query_type"], "semantic")
        self.assertEqual(kwargs["semantic_configuration_name"], "semantic-config")

    def test_search_kwargs_can_request_semantic_captions(self):
        config = make_config()
        metadata = make_metadata()

        kwargs = retrieval._build_search_kwargs(
            config,
            retrieval.ICT_CAMPUS_MATERIALS_PROFILE,
            "wo steht sql schluessel",
            50,
            metadata,
            include_captions=True,
        )

        self.assertEqual(kwargs["query_caption"], "extractive")
        self.assertFalse(kwargs["query_caption_highlight_enabled"])

    def test_auto_excerpt_mode_uses_captions_unless_query_needs_full_context(self):
        config = make_config()

        self.assertTrue(retrieval._should_use_captions("Wo steht SQL Schluessel?", config, "semantic-config"))
        self.assertFalse(
            retrieval._should_use_captions("Fasse SQL Einfuehrung.pptx zusammen", config, "semantic-config")
        )

    def test_caption_excerpt_replaces_full_chunk_when_enabled(self):
        formatted = retrieval._format_result(
            {
                "chunk": "Sehr langer Chunk mit viel Kontext.",
                "title": "SQL Schluessel.pptx",
                "@search.captions": [{"text": "Kurzer relevanter Ausschnitt."}],
            },
            make_config(),
            use_captions=True,
        )

        self.assertEqual(formatted["excerpt"], "Kurzer relevanter Ausschnitt.")
        self.assertEqual(formatted["excerpt_source"], "semantic_caption")

    def test_filename_query_uses_metadata_search_and_returns_configured_result_limit(self):
        documents = [
            {"chunk_id": str(index), "chunk": f"excerpt {index}", "title": "Auftrag SQL Schluessel.pdf"}
            for index in range(12)
        ]
        client = FakeSearchClient(documents)

        with (
            patch.object(retrieval.SearchConfig, "from_env", return_value=make_config()),
            patch.object(retrieval, "get_search_client", return_value=client),
            patch.object(retrieval, "get_search_index_metadata", return_value=make_metadata()),
        ):
            payload = json.loads(
                retrieval.search_learning_materials(
                    "Auftrag SQL Schluessel.pdf",
                    retrieval.ICT_CAMPUS_MATERIALS_PROFILE,
                    top=99,
                )
            )

        self.assertEqual(payload["status"], "ok")
        self.assertEqual(payload["retrieval"]["strategy"], "file_metadata_search")
        self.assertEqual(payload["retrieval"]["candidate_top"], 50)
        self.assertEqual(payload["retrieval"]["result_top"], 5)
        self.assertTrue(payload["retrieval"]["captions_enabled"])
        self.assertEqual(len(payload["results"]), 5)
        self.assertEqual(client.calls[0]["search_fields"], ["title", "storage_path"])

    def test_exact_filename_matches_are_ranked_before_neighboring_files(self):
        documents = [
            {"chunk_id": "1", "chunk": "extended", "title": "Auftrag SQL DML erweitert.pdf"},
            {"chunk_id": "2", "chunk": "exact", "title": "Auftrag SQL DML.pdf"},
        ]

        ranked = retrieval._format_documents(
            documents,
            make_config(),
            top=2,
            file_query="Auftrag SQL DML.pdf",
        )

        self.assertEqual(ranked[0]["file_name"], "Auftrag SQL DML.pdf")


if __name__ == "__main__":
    unittest.main()
