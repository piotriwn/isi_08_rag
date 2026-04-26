from langchain_core.documents import Document

from modules.models import Article


def build_documents(articles: list[Article]) -> list[Document]:
    documents = []
    for art in articles:
        parts = []
        for block in art.content_blocks:
            if block.type == "paragraph":
                parts.append(block.text)
            elif block.type == "ordered_list":
                parts.append("\n".join(
                    f"{item.index}. {item.text}" for item in block.items
                ))
        page_content = "\n\n".join(parts)
        metadata = {
            "article_label": art.article_label,
            "chapter_label": art.chapter_label,
            "chapter_title": art.chapter_title,
            "source_order": art.source_order,
        }
        if art.section_title is not None:
            metadata["section_title"] = art.section_title
        documents.append(Document(page_content=page_content, metadata=metadata))
    return documents
