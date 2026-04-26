import pytest
from langchain_core.documents import Document

from modules.models import ConstitutionAnswer
from modules.query import format_context


# ---------------------------------------------------------------------------
# format_context
# ---------------------------------------------------------------------------

@pytest.fixture
def two_docs():
    return [
        Document(
            page_content="Sejm składa się z 460 posłów.",
            metadata={"article_label": "Art. 96",
                      "chapter_label": "Rozdział IV"},
        ),
        Document(
            page_content="Kadencja Sejmu trwa 4 lata.",
            metadata={
                "article_label": "Art. 98",
                "chapter_label": "Rozdział IV",
                "section_title": "Kadencja",
            },
        ),
    ]


def test_format_context_contains_article_labels(two_docs):
    result = format_context(two_docs)
    assert "Art. 96" in result
    assert "Art. 98" in result


def test_format_context_contains_chapter_label(two_docs):
    result = format_context(two_docs)
    assert "Rozdział IV" in result


def test_format_context_section_title_included_when_present(two_docs):
    result = format_context(two_docs)
    assert "Kadencja" in result


def test_format_context_section_title_absent_when_missing(two_docs):
    # Only the first doc has no section_title — its header must not contain "None"
    result = format_context([two_docs[0]])
    assert "None" not in result


def test_format_context_separator_between_blocks(two_docs):
    result = format_context(two_docs)
    assert "---" in result


def test_format_context_page_content_present(two_docs):
    result = format_context(two_docs)
    assert "Sejm składa się z 460 posłów." in result
    assert "Kadencja Sejmu trwa 4 lata." in result


def test_format_context_empty_list():
    assert format_context([]) == ""


# ---------------------------------------------------------------------------
# ConstitutionAnswer schema
# ---------------------------------------------------------------------------

def test_constitution_answer_fields_exist():
    a = ConstitutionAnswer(answer="test", articles=["Art. 1"], refusal=False)
    assert a.answer == "test"
    assert a.articles == ["Art. 1"]
    assert a.refusal is False


def test_constitution_answer_refusal_true():
    a = ConstitutionAnswer(
        answer="Nie znalazłem odpowiedzi w Konstytucji.",
        articles=[],
        refusal=True,
    )
    assert a.refusal is True
    assert a.articles == []


def test_constitution_answer_articles_multiple():
    a = ConstitutionAnswer(answer="...", articles=[
                           "Art. 154", "Art. 156"], refusal=False)
    assert len(a.articles) == 2


def test_constitution_answer_articles_is_list_of_str():
    a = ConstitutionAnswer(answer="...", articles=["Art. 98"], refusal=False)
    assert isinstance(a.articles, list)
    assert all(isinstance(x, str) for x in a.articles)
