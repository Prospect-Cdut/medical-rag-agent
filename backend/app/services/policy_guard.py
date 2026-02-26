from app.models.schemas import ChatResponse, LanguageType, RoleType


def _txt(language: LanguageType, zh: str, en: str) -> str:
    return zh if language == "zh" else en


def enforce_role_policy(response: ChatResponse, role: RoleType, language: LanguageType) -> ChatResponse:
    if role == "doctor":
        return response

    if role == "medical_student":
        response.initial_management = [
            _txt(
                language,
                "仅用于教学：建议在上级医师指导下结合检查结果制定处理方案。",
                "Educational only: finalize management with supervising physician and objective findings.",
            )
        ]
        response.drug_cautions = [
            _txt(
                language,
                "医学生模式不提供处方级用药建议，请参考指南并由执业医师决策。",
                "Student mode does not provide prescription-level advice. Follow guidelines and licensed physician decisions.",
            )
        ]
        return response

    # researcher
    response.initial_management = []
    response.drug_cautions = [
        _txt(
            language,
            "科研模式默认不提供治疗建议，请聚焦证据与文献结论。",
            "Research mode does not provide treatment advice by default; focus on evidence and literature findings.",
        )
    ]
    response.evidence.append(
        _txt(
            language,
            "当前为科研角色输出，治疗建议已按策略关闭。",
            "Current role is researcher; treatment guidance is disabled by policy.",
        )
    )
    return response
