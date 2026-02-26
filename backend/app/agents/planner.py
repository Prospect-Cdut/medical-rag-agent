from app.models.schemas import LanguageType, RoleType


def build_plan(query: str, role: RoleType, language: LanguageType) -> list[str]:
    """Create a minimal plan-and-solve task list for medical QA.

    This is a lightweight planner for sprint MVP. It will be replaced by
    a richer LangGraph planner in later iterations.
    """
    if language == "zh":
        tasks = [
            "识别问题类型与风险级别",
            "抽取关键症状与病史线索",
            "调用知识检索工具获取证据",
            "生成结构化医学回答并附引用",
        ]
    else:
        tasks = [
            "Classify query type and risk level",
            "Extract key symptoms and history signals",
            "Retrieve evidence via knowledge tools",
            "Generate structured medical response with citations",
        ]

    if role == "researcher":
        tasks.append("Prioritize evidence-focused wording and avoid treatment directives")

    # Keep first line anchored to current question context.
    anchor = f"Q: {query.strip()[:120]}"
    return [anchor] + tasks
