# Constitution RAG — System Q&A nad Konstytucją RP

Ten projekt implementuje system pytanie-odpowiedź oparty na wzorcu RAG (Retrieval-Augmented Generation) dla tekstu Konstytucji Rzeczypospolitej Polskiej.

Użytkownik zadaje pytanie po polsku. System wyszukuje semantycznie pasujące artykuły Konstytucji, przekazuje je jako kontekst do modelu językowego i generuje odpowiedź **wyłącznie** na ich podstawie, zawsze podając numer artykułu. Jeśli odpowiedź nie wynika z żadnego pobranego fragmentu, system odmawia zamiast halucynować.

Kluczowa właściwość tego podejścia: LLM nie odpowiada z własnej pamięci — jest jedynie warstwą formulowania odpowiedzi nad konkretnymi, cytowalnymi artykułami prawnymi. Dzięki temu każda odpowiedź jest weryfikowalna.


## Architektura

Przepływ danych wygląda następująco:

```
pytanie użytkownika
      ↓
  embedding pytania (OpenAI Embeddings)
      ↓
  similarity search w ChromaDB  →  top-3 artykuły Konstytucji
      ↓
  formatowanie kontekstu (article_label + treść)
      ↓
  prompt = system_prompt + kontekst + pytanie
      ↓
  LLM (OpenAI Chat)  →  ConstitutionAnswer { answer, articles, refusal }
```

Odpowiedź zwracana jest jako obiekt Pydantic z trzema polami: treść (`answer`), lista cytowanych artykułów (`articles`) i flaga odmowy (`refusal`).


## Jak uruchomić

Wymagane: Python ≥ 3.13, Poetry, klucz API OpenAI w pliku `.env` jako `OPENAI_API_KEY`.

```bash
poetry install
poetry run jupyter lab notebook.ipynb
```

Testy jednostkowe (parser, document builder, query):

```bash
poetry run pytest tests/ -v
```

Pliki `data/konstytucja_articles.json` i `data/konstytucja_html.md` są już w repozytorium. Indeks ChromaDB nie jest commitowany — zostanie zbudowany automatycznie przy pierwszym uruchomieniu.


## Dane wejściowe i preprocessing

Tekst Konstytucji pochodzi z oficjalnych plików HTML (`consitution_html/chapter1.html` … `chapter13.html`). Parser (`modules/constitution_html_parser.py`) przetwarza je jednorazowo — wykrywa granice rozdziałów, sekcji i artykułów na podstawie struktury tagów HTML — i zapisuje wynik do `data/konstytucja_articles.json`. To jedyny etap, który nie musi być powtarzany.

Każdy artykuł w JSON zawiera metadane (`article_label`, `chapter_label`, `chapter_title`, `section_title`) oraz ustrukturyzowaną treść jako listę bloków: akapitów (`paragraph`) i list numerowanych (`ordered_list`). Taki podział odzwierciedla naturalną strukturę przepisów prawnych z ustępami ponumerowanymi:

```json
  {
    "chapter_label": "Rozdział V",
    "chapter_title": "PREZYDENT RZECZYPOSPOLITEJ POLSKIEJ",
    "section_title": null,
    "article_label": "Art. 130",
    "content_blocks": [
      {
        "type": "paragraph",
        "text": "\"Obejmując z woli Narodu urząd Prezydenta Rzeczypospolitej Polskiej, uroczyście przysięgam, że dochowam wierności postanowieniom Konstytucji, będę strzegł niezłomnie godności Narodu, niepodległości i bezpieczeństwa Państwa, a dobro Ojczyzny oraz pomyślność obywateli będą dla mnie zawsze najwyższym nakazem\"."
      },
      {
        "type": "paragraph",
        "text": "Przysięga może być złożona z dodaniem zdania \"Tak mi dopomóż Bóg\"."
      }
    ],
    "source_file": "chapter5.html",
    "source_order": 130
  }
```

Klasy Pydantic w `modules/models.py` — `Article` i `ContentBlock` — są bezpośrednim odwzorowaniem tego formatu.


## Pipeline indeksowania

`build_index` ładuje artykuły z JSON, konwertuje je na obiekty `Document` LangChain i buduje indeks wektorowy.

Kluczowa decyzja chunkingowa: jeden `Document` = jeden artykuł Konstytucji. Zamiast ciąć tekst po arbitralnej liczbie znaków, jednostką jest naturalna granica prawna. Dzięki temu retrieval zwraca pełne, logiczne przepisy, a cytowanie źródła sprowadza się do podania numeru artykułu już dostępnego w `metadata`.

Indeks ChromaDB jest persystowany na dysku (`data/chroma/`). Przy kolejnych uruchomieniach jest ładowany bez ponownego generowania embeddingów — kosztowny krok API wywoływany jest tylko raz lub przy wymuszonym `force_reindex=True`.


## Pipeline zapytań

Retriever pobiera 3 artykuły najbliższe semantycznie pytaniu użytkownika. Przed przekazaniem do promptu każdy dokument jest opatrzony nagłówkiem z numerem artykułu i rozdziału — dzięki temu model widzi nie tylko treść, ale też jej źródło i może je zacytować.

System prompt ogranicza model ściśle do dostarczonego kontekstu i wymaga odpowiedzi w konkretnym formacie. Użycie `with_structured_output(ConstitutionAnswer)` gwarantuje, że odpowiedź zawsze zawiera pola `answer`, `articles` i `refusal` — niezależnie od treści pytania.

Funkcja `answer_question` scala oba etapy: uruchamia łańcuch RAG i równolegle zbiera oceny podobieństwa (`similarity_search_with_score`) dla diagnostyki jakości retrieval.
