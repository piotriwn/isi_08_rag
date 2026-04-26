from pathlib import Path

import pytest

from modules.constitution_html_parser import ConstitutionHtmlParser
from modules.document_builder import build_documents


PROJECT_DIR = Path(__file__).parent.parent


@pytest.fixture(scope="session")
def documents():
    parser = ConstitutionHtmlParser(PROJECT_DIR)
    parser.parse_articles()
    return build_documents(parser.articles)


@pytest.fixture(scope="session")
def by_label(documents):
    return {doc.metadata["article_label"]: doc for doc in documents}


def test_document_count(documents):
    assert len(documents) == 243


def test_first_document_metadata(documents):
    assert documents[0].metadata["article_label"] == "Art. 1"
    assert documents[0].metadata["chapter_label"] == "Rozdział I"
    assert documents[0].metadata["source_order"] == 1


def test_first_document_page_content_nonempty(documents):
    assert isinstance(documents[0].page_content, str)
    assert len(documents[0].page_content) > 0


def test_ordered_list_article_has_numbered_lines(by_label):
    art41 = by_label["Art. 41"]
    assert "1." in art41.page_content
    assert "5." in art41.page_content


def test_section_title_in_metadata_when_present(documents):
    with_section = [d for d in documents if "section_title" in d.metadata]
    assert len(with_section) > 0


def test_section_title_absent_when_none(documents):
    assert "section_title" not in documents[0].metadata


def test_source_file_not_in_metadata(documents):
    for doc in documents:
        assert "source_file" not in doc.metadata


def test_content_blocks_not_in_metadata(documents):
    for doc in documents:
        assert "content_blocks" not in doc.metadata
