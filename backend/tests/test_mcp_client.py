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


def test_extract_references_from_structured_content_deduplicates() -> None:
    payload = {
        "structuredContent": {
            "citations": [
                {
                    "source": "docs/a.pdf",
                    "text_snippet": "snippet-a",
                    "metadata": {"title": "A"},
                },
                {
                    "source": "docs/b.pdf",
                    "text_snippet": "snippet-b",
                },
                {
                    "source": "docs/a.pdf",
                    "text_snippet": "snippet-a2",
                    "metadata": {"title": "A2"},
                },
            ]
        }
    }

    refs = MCPKnowledgeClient._extract_references_from_structured_content(payload)
    assert len(refs) == 2
    assert refs[0]["title"] == "A"
    assert refs[0]["source"] == "docs/a.pdf"
    assert refs[0]["snippet"] == "snippet-a"
    assert refs[1]["title"] == "Retrieved evidence"
    assert refs[1]["source"] == "docs/b.pdf"


def test_extract_references_from_structured_content_uses_metadata_source_fallback() -> None:
    payload = {
        "structuredContent": {
            "citations": [
                {
                    "text_snippet": "snippet-no-direct-source",
                    "metadata": {
                        "title": "Resp guideline",
                        "source_path": "medical-rag-agent/data/raw/guidelines_zh/临床诊疗指南-呼吸.pdf",
                    },
                }
            ]
        }
    }

    refs = MCPKnowledgeClient._extract_references_from_structured_content(payload)
    assert len(refs) == 1
    assert refs[0]["title"] == "Resp guideline"
    assert refs[0]["source"].endswith("临床诊疗指南-呼吸.pdf")
    assert refs[0]["snippet"] == "snippet-no-direct-source"
