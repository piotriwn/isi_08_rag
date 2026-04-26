from pathlib import Path

import pytest

from modules.constitution_html_parser import ConstitutionHtmlParser

PROJECT_DIR = Path(__file__).parent.parent


@pytest.fixture(scope="session")
def articles():
    parser = ConstitutionHtmlParser(PROJECT_DIR)
    return parser.parse_articles()


@pytest.fixture(scope="session")
def by_label(articles):
    return {art.article_label: art for art in articles}


# ---------------------------------------------------------------------------
# JSON cache round-trip
# ---------------------------------------------------------------------------


def test_cache_round_trip(tmp_path, articles):
    parser = ConstitutionHtmlParser(PROJECT_DIR)
    parser.articles = articles
    parser.cache_path = tmp_path / "cache.json"
    parser.save_cache()

    parser2 = ConstitutionHtmlParser(PROJECT_DIR)
    parser2.cache_path = tmp_path / "cache.json"
    loaded = parser2.load_cache()

    assert loaded == articles


# ---------------------------------------------------------------------------
# Structural totals
# ---------------------------------------------------------------------------


def test_total_article_count(articles):
    assert len(articles) == 243


def test_total_chapter_count(articles):
    chapters = {(art.chapter_label, art.chapter_title) for art in articles}
    assert len(chapters) == 13


# ---------------------------------------------------------------------------
# Simple paragraph articles
# ---------------------------------------------------------------------------


def test_art_1(by_label):
    art = by_label["Art. 1"]
    assert art.chapter_label == "Rozdział I"
    assert len(art.content_blocks) == 1
    block = art.content_blocks[0]
    assert block.type == "paragraph"
    assert block.text == "Rzeczpospolita Polska jest dobrem wspólnym wszystkich obywateli."


def test_art_30(by_label):
    art = by_label["Art. 30"]
    assert art.chapter_label == "Rozdział II"
    assert len(art.content_blocks) == 1
    block = art.content_blocks[0]
    assert block.type == "paragraph"
    assert block.text.startswith(
        "Przyrodzona i niezbywalna godność człowieka stanowi źródło")


def test_art_243(by_label, articles):
    art = by_label["Art. 243"]
    assert art.chapter_label == "Rozdział XIII"
    assert art.content_blocks[0].type == "paragraph"
    assert art.content_blocks[0].text.startswith(
        "Konstytucja Rzeczypospolitej Polskiej wchodzi w życie")
    assert articles[-1].article_label == "Art. 243"


# ---------------------------------------------------------------------------
# Ordered-list articles
# ---------------------------------------------------------------------------


def test_art_41_five_list_items(by_label):
    """Art. 41 is a single OL with 5 items."""
    art = by_label["Art. 41"]
    assert len(art.content_blocks) == 1
    block = art.content_blocks[0]
    assert block.type == "ordered_list"
    assert len(block.items) == 5
    assert block.items[0].text.startswith(
        "Każdemu zapewnia się nietykalność osobistą")
    assert block.items[4].text == "Każdy bezprawnie pozbawiony wolności ma prawo do odszkodowania."


def test_art_235_seven_list_items(by_label):
    """Art. 235 (chapter XII) is a single OL with 7 items."""
    art = by_label["Art. 235"]
    assert art.chapter_label == "Rozdział XII"
    assert len(art.content_blocks) == 1
    block = art.content_blocks[0]
    assert block.type == "ordered_list"
    assert len(block.items) == 7
    assert block.items[0].text.startswith(
        "Projekt ustawy o zmianie Konstytucji może przedłożyć")


def test_art_146_list_with_nested_subitems(by_label):
    """Art. 146 has a 4-item OL; item 4 contains the 1)-12) sub-items concatenated."""
    art = by_label["Art. 146"]
    assert len(art.content_blocks) == 1
    block = art.content_blocks[0]
    assert block.type == "ordered_list"
    assert len(block.items) == 4
    assert block.items[0].text == (
        "Rada Ministrów prowadzi politykę wewnętrzną i zagraniczną Rzeczypospolitej Polskiej."
    )
    # item 4 embeds the numbered sub-items as plain text
    assert "zapewnia wykonanie ustaw" in block.items[3].text
    assert "określa organizację i tryb swojej pracy" in block.items[3].text
