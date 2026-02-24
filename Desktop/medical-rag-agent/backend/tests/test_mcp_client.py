from app.services.mcp_client import MCPKnowledgeClient


def test_extract_references_from_markdown_deduplicates() -> None:
    markdown = """
## 检索结果
- [1] `docs/a.pdf` (p.1)
- [2] `docs/b.pdf`
- [3] `docs/a.pdf` (p.2)
"""
    refs = MCPKnowledgeClient._extract_references_from_markdown(markdown)
    assert len(refs) == 2
    assert refs[0]["source"] == "docs/a.pdf"
    assert refs[1]["source"] == "docs/b.pdf"


def test_extract_text_content() -> None:
    payload = {
        "content": [
            {"type": "text", "text": "line1"},
            {"type": "text", "text": "line2"},
            {"type": "image", "data": "..."},
        ]
    }
    text = MCPKnowledgeClient._extract_text_content(payload)
    assert text == "line1\nline2"
