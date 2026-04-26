from langchain_core.documents import Document


def format_context(docs: list[Document]) -> str:
    blocks = []
    for doc in docs:
        m = doc.metadata
        header = f"[{m['article_label']} | {m['chapter_label']}]"
        if "section_title" in m:
            header += f" {m['section_title']}"
        blocks.append(f"{header}\n{doc.page_content}")
    return "\n\n---\n\n".join(blocks)
