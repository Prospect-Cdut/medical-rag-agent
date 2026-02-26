import asyncio

from app.agents.medical_agent import MedicalAgent


def test_medical_agent_runs_langgraph_and_returns_response(monkeypatch) -> None:
    async def _fake_query_knowledge_hub(*args, **kwargs):
        return [{"title": "guideline-a", "source": "docs/a.pdf"}]

    agent = MedicalAgent()
    monkeypatch.setattr(agent.mcp, "query_knowledge_hub", _fake_query_knowledge_hub)

    result = asyncio.run(
        agent.run(
            query="患者发热咳嗽三天，伴乏力",
            role="doctor",
            language="zh",
            slots={"chief_complaint": "发热咳嗽三天"},
            chat_history=[{"role": "user", "query": "第一轮问题"}],
        )
    )

    assert len(result.suspected_diagnoses) >= 1
    assert len(result.citations) == 1
    assert result.citations[0].source == "docs/a.pdf"
    assert any("历史对话消息数" in line for line in result.evidence)
