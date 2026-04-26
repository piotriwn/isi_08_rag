from typing import Annotated, Literal

from pydantic import BaseModel, Field


class ParagraphBlock(BaseModel):
    type: Literal["paragraph"]
    text: str


class ListItem(BaseModel):
    index: int
    text: str


class OrderedListBlock(BaseModel):
    type: Literal["ordered_list"]
    items: list[ListItem]


ContentBlock = Annotated[ParagraphBlock | OrderedListBlock, Field(discriminator="type")]


class Article(BaseModel):
    article_label: str
    chapter_label: str
    chapter_title: str
    section_title: str | None
    content_blocks: list[ContentBlock]
    source_file: str
    source_order: int


class ConstitutionAnswer(BaseModel):
    answer: str = Field(description="Krótka odpowiedź na pytanie użytkownika")
    articles: list[str] = Field(description="Lista artykułów użytych w odpowiedzi, np. ['Art. 154', 'Art. 156']")
    refusal: bool = Field(description="True gdy brak odpowiedzi w kontekście; wtedy answer zawiera formułę odmowy")
