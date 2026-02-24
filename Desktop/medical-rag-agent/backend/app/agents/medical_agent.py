from __future__ import annotations

from typing import Any, TypedDict

from langgraph.graph import END, START, StateGraph

from app.agents.planner import build_plan
from app.agents.react_executor import build_react_trace
from app.models.schemas import ChatResponse, Citation, LanguageType, RoleType
from app.services.mcp_client import MCPKnowledgeClient


class AgentGraphState(TypedDict, total=False):
    query: str
    role: RoleType
    language: LanguageType
    slots: dict[str, Any]
    chat_history: list[dict[str, Any]]
    plan: list[str]
    react_trace: list[str]
    retrieval: list[dict[str, str]]
    response: ChatResponse


class MedicalAgent:
    def __init__(self) -> None:
        self.mcp = MCPKnowledgeClient()
        self.graph = self._build_graph()

    @staticmethod
    def _txt(language: LanguageType, zh: str, en: str) -> str:
        return zh if language == "zh" else en

    def _build_graph(self):
        workflow = StateGraph(AgentGraphState)
        workflow.add_node("plan", self._plan_node)
        workflow.add_node("react", self._react_node)
        workflow.add_node("retrieve", self._retrieve_node)
        workflow.add_node("build_response", self._build_response_node)
        workflow.add_edge(START, "plan")
        workflow.add_edge("plan", "react")
        workflow.add_edge("react", "retrieve")
        workflow.add_edge("retrieve", "build_response")
        workflow.add_edge("build_response", END)
        return workflow.compile()

    def _plan_node(self, state: AgentGraphState) -> dict[str, list[str]]:
        return {
            "plan": build_plan(
                query=state["query"],
                role=state["role"],
                language=state["language"],
            )
        }

    def _react_node(self, state: AgentGraphState) -> dict[str, list[str]]:
        return {"react_trace": build_react_trace(language=state["language"])}

    async def _retrieve_node(self, state: AgentGraphState) -> dict[str, list[dict[str, str]]]:
        retrieval = await self.mcp.query_knowledge_hub(query=state["query"], top_k=5)
        return {"retrieval": retrieval}

    def _build_response_node(self, state: AgentGraphState) -> dict[str, ChatResponse]:
        language = state["language"]
        role = state["role"]
        slots = state.get("slots", {})
        plan = state.get("plan", [])
        react_trace = state.get("react_trace", [])
        retrieval = state.get("retrieval", [])
        chat_history = state.get("chat_history", [])

        citations = [
            Citation(
                title=item.get("title", "unknown"),
                source=item.get("source", "unknown"),
            )
            for item in retrieval
        ]
        if not citations:
            citations = [
                Citation(
                    title=self._txt(language, "临床指南占位来源", "Clinical guideline placeholder"),
                    source="to-be-linked",
                )
            ]

        evidence = [
            self._txt(
                language,
                "症状提示呼吸系统及全身炎症相关表现。",
                "Symptoms indicate airway/systemic inflammatory involvement.",
            ),
            self._txt(
                language,
                f"解析到主诉：{slots.get('chief_complaint', 'N/A')}",
                f"Parsed chief complaint: {slots.get('chief_complaint', 'N/A')}",
            ),
            self._txt(language, f"当前角色：{role}", f"Current role: {role}"),
        ]
        if chat_history:
            evidence.append(
                self._txt(
                    language,
                    f"历史对话消息数：{len(chat_history)}",
                    f"History message count: {len(chat_history)}",
                )
            )

        evidence.extend(plan[:3])
        evidence.extend(react_trace[:2])

        response = ChatResponse(
            suspected_diagnoses=[
                self._txt(language, "呼吸道感染", "Respiratory infection"),
                self._txt(language, "社区获得性肺炎", "Community-acquired pneumonia"),
            ],
            evidence=evidence,
            recommended_exams=[
                "CBC",
                "CRP",
                self._txt(language, "胸部X线", "Chest X-ray"),
            ],
            initial_management=[
                self._txt(language, "补液与休息", "Hydration and rest"),
                self._txt(language, "对症治疗", "Symptom-directed therapy"),
                self._txt(
                    language,
                    "若出现红旗症状需立即升级处置。",
                    "Escalate care immediately if red flags emerge.",
                ),
            ],
            drug_cautions=[
                self._txt(
                    language,
                    "抗感染治疗前应核对过敏史和药物相互作用。",
                    "Verify allergy history and drug interactions before anti-infective treatment.",
                )
            ],
            red_flags=[
                self._txt(language, "呼吸困难加重", "Worsening dyspnea"),
                "SpO2 drop",
                self._txt(language, "持续高热", "Persistent high fever"),
            ],
            citations=citations,
        )
        return {"response": response}

    async def run(
        self,
        query: str,
        role: RoleType,
        language: LanguageType,
        slots: dict,
        chat_history: list[dict] | None = None,
    ) -> ChatResponse:
        final_state = await self.graph.ainvoke(
            {
                "query": query,
                "role": role,
                "language": language,
                "slots": slots,
                "chat_history": chat_history or [],
            }
        )
        response = final_state.get("response")
        if not isinstance(response, ChatResponse):
            raise RuntimeError("LangGraph execution did not produce a valid ChatResponse")
        return response
