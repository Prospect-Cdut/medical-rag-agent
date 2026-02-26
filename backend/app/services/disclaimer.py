from app.models.schemas import LanguageType, RoleType


DISCLAIMER_ZH = (
    "本回答仅用于临床决策支持与教学参考，不能替代执业医师的独立判断。"
    "对于急危重症或高风险病例，请立即遵循院内流程并进行上级会诊。"
)

DISCLAIMER_EN = (
    "This response is for clinical decision support and educational use only, and does not replace licensed physician judgment. "
    "For urgent or high-risk cases, follow institutional protocols and seek immediate specialist consultation."
)


def maybe_add_disclaimer(role: RoleType, initial_management: list[str], language: LanguageType) -> str | None:
    if not initial_management:
        return None

    if role not in {"doctor", "medical_student"}:
        return None

    return DISCLAIMER_ZH if language == "zh" else DISCLAIMER_EN
