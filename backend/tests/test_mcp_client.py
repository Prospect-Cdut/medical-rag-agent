import asyncio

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


def test_prepare_retry_query_removes_punctuation() -> None:
    query = "患者发热、咳嗽3天，伴乏力。"
    cleaned = MCPKnowledgeClient._prepare_retry_query(query)
    assert cleaned == "患者发热咳嗽3天伴乏力"


def test_query_knowledge_hub_retries_on_empty_result() -> None:
    client = MCPKnowledgeClient()
    calls: list[dict[str, object]] = []

    async def fake_invoke_tool(tool_name: str, arguments: dict[str, object]) -> dict[str, object]:
        calls.append(arguments)
        if len(calls) == 1:
            return {"structuredContent": {"citations": []}, "content": [{"type": "text", "text": ""}]}
        return {
            "structuredContent": {
                "citations": [
                    {
                        "source": "docs/resp.pdf",
                        "text_snippet": "evidence",
                        "metadata": {"title": "Resp"},
                    }
                ]
            }
        }

    client._invoke_tool = fake_invoke_tool  # type: ignore[method-assign]
    refs = asyncio.run(client.query_knowledge_hub("患者发热、咳嗽3天，伴乏力。", top_k=5))
    assert len(refs) == 1
    assert refs[0]["source"] == "docs/resp.pdf"
    assert len(calls) == 2
    assert calls[1]["top_k"] == 8
