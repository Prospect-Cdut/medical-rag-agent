from app.models.schemas import LanguageType


def build_react_trace(language: LanguageType) -> list[str]:
    """Return lightweight ReAct-style execution trace labels."""
    if language == "zh":
        return [
            "Thought: 需要先检索证据再给出结论",
            "Action: query_knowledge_hub",
            "Observation: 已获取候选证据",
            "Thought: 结合证据组织结构化回答",
        ]
    return [
        "Thought: Retrieve evidence before giving conclusions",
        "Action: query_knowledge_hub",
        "Observation: Candidate evidence retrieved",
        "Thought: Compose structured answer grounded in evidence",
    ]
