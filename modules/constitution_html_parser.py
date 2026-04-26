import json
import re
from pathlib import Path

from bs4 import BeautifulSoup

from modules.models import Article


class ConstitutionHtmlParser:
    DOCUMENT_TITLE = "Konstytucja Rzeczypospolitej Polskiej"

    def __init__(self, project_dir: Path):
        self.project_dir = project_dir
        self.input_dir = project_dir / "consitution_html"
        self.output_path = project_dir / "data" / "konstytucja_html.md"
        self.cache_path = project_dir / "data" / "konstytucja_articles.json"
        self.chapter_paths = sorted(
            self.input_dir.glob("chapter*.html"),
            key=lambda p: int(re.search(r"\d+", p.stem).group()),
        )
        self.articles = []

    def _clean_html(self, html: str) -> str:
        html = re.sub(r"<APM_DO_NOT_TOUCH.*?</APM_DO_NOT_TOUCH>",
                      "", html, flags=re.IGNORECASE | re.DOTALL)
        html = re.sub(r"<script\b.*?</script>", "", html,
                      flags=re.IGNORECASE | re.DOTALL)
        return html

    def _text(self, node) -> str:
        return " ".join(node.get_text().split())

    def _parse_single_file(self, path: Path, source_order_start: int) -> list[Article]:
        soup = BeautifulSoup(self._clean_html(
            path.read_text(encoding="utf-8")), "html.parser")
        root = soup.find("blockquote") or soup.body

        chapter_label = chapter_title = section_title = None
        current = None
        articles = []
        n = source_order_start

        for node in root.find_all(["b", "p", "ol"]):
            tag = node.name.lower()

            if tag == "b":
                # Skip <B> nested inside another <B> (e.g. bold text inside a heading)
                if node.find_parent("b"):
                    continue
                # Skip <B> whose enclosing <P> is a chapter heading (P contains "Rozdział")
                parent_p = node.find_parent("p")
                if parent_p and self._text(parent_p.find("b") or node).startswith("Rozdział"):
                    continue
                # Top-level <B> = article or section heading: <B><P>Art. N.</P></B>
                p_inside = node.find("p")
                text = self._text(p_inside if p_inside else node)
                if not text:
                    continue
                if text.startswith("Art."):
                    if current is not None:
                        articles.append(Article.model_validate(current))
                    current = {
                        "chapter_label": chapter_label,
                        "chapter_title": chapter_title,
                        "section_title": section_title,
                        "article_label": text.rstrip("."),
                        "content_blocks": [],
                        "source_file": path.name,
                        "source_order": n,
                    }
                    n += 1
                else:
                    section_title = text  # e.g. "ZASADY OGÓLNE"

            elif tag == "p":
                # Skip <P> inside a heading <B> or inside a list
                if node.find_parent("b") or node.find_parent(["ol", "li"]):
                    continue
                # Skip non-content paragraphs (e.g. signature line at end of file)
                if str(node.get("align", "")).lower() == "right":
                    continue
                b = node.find("b")
                if b:
                    # <P> containing <B>: chapter heading if B text starts with "Rozdział"
                    if self._text(b).startswith("Rozdział"):
                        if current is not None:
                            articles.append(current)
                            current = None
                        words = self._text(node).split()
                        chapter_label = f"{words[0]} {words[1]}"
                        chapter_title = " ".join(words[2:])
                        section_title = None
                    continue  # not body text either way
                # Plain <P> — body paragraph for the current article
                if current:
                    t = self._text(node)
                    if t:
                        current["content_blocks"].append(
                            {"type": "paragraph", "text": t})

            elif tag == "ol":
                if node.find_parent(["ol", "li"]) or node.find_parent("b"):
                    continue
                if current:
                    items = []
                    for i, li in enumerate(node.find_all("li"), 1):
                        li_copy = BeautifulSoup(
                            str(li), "html.parser").find("li")
                        for nested in li_copy.find_all("li"):
                            nested.decompose()
                        t = self._text(li_copy)
                        if t:
                            items.append({"index": i, "text": t})
                    if items:
                        current["content_blocks"].append(
                            {"type": "ordered_list", "items": items})

        if current is not None:
            articles.append(Article.model_validate(current))
        return articles

    def parse_articles(self) -> list[Article]:
        all_articles = []
        n = 1
        for path in self.chapter_paths:
            chapter_articles = self._parse_single_file(path, n)
            all_articles.extend(chapter_articles)
            n += len(chapter_articles)
        self.articles = all_articles
        return all_articles

    def build_markdown(self) -> str:
        if not self.articles:
            self.parse_articles()

        lines = [f"# {self.DOCUMENT_TITLE}"]
        active_chapter = active_section = None

        for art in self.articles:
            chapter_key = (art.chapter_label, art.chapter_title)
            if chapter_key != active_chapter:
                lines += ["",
                          f"## {art.chapter_label}. {art.chapter_title}"]
                active_chapter = chapter_key
                active_section = None

            if art.section_title and art.section_title != active_section:
                lines += ["", f"### {art.section_title}"]
                active_section = art.section_title

            lines += ["", f"#### {art.article_label}"]
            for block in art.content_blocks:
                lines.append("")
                if block.type == "paragraph":
                    lines.append(block.text)
                elif block.type == "ordered_list":
                    for item in block.items:
                        lines.append(f"{item.index}. {item.text}")

        return re.sub(r"\n{3,}", "\n\n", "\n".join(lines).strip() + "\n")

    def save_markdown(self, markdown: str) -> Path:
        self.output_path.parent.mkdir(parents=True, exist_ok=True)
        self.output_path.write_text(markdown, encoding="utf-8")
        return self.output_path

    def save_cache(self) -> Path:
        self.cache_path.parent.mkdir(parents=True, exist_ok=True)
        self.cache_path.write_text(
            json.dumps([art.model_dump() for art in self.articles],
                       ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        return self.cache_path

    def load_cache(self) -> list[Article]:
        data = json.loads(self.cache_path.read_text(encoding="utf-8"))
        self.articles = [Article.model_validate(d) for d in data]
        return self.articles
