from typing import Literal, Dict
import os
from pydantic import BaseModel, Field

from dotenv import load_dotenv as _load_dotenv
_load_dotenv()

from langchain_openai import ChatOpenAI
from langchain_deepseek import ChatDeepSeek
from langchain.agents import AgentExecutor, create_tool_calling_agent
from langchain_core.runnables import ConfigurableField
from langchain_core.caches import InMemoryCache
from langchain_core.globals import set_llm_cache
set_llm_cache(InMemoryCache())

from .Prompt import PromptClass
from .Memory import MemoryClass
from .Emotion import EmotionClass
from .Tools import (
    web_search,
    get_info_from_local,
    create_todo,
    checkSchedule,
    SetSchedule,
    SearchSchedule,
    ModifySchedule,
    DelSchedule,
    ConfirmDelSchedule,
)


class RouteDecision(BaseModel):
    agent: Literal["rag", "calendar", "general"] = Field(description="which specialized agent should handle the query")
    reason: str = Field(description="short rationale of the routing decision")


class MultiAgentOrchestrator:
    def __init__(self):
        fallback_llm = ChatDeepSeek(model=os.getenv("BACKUP_MODEL"))
        self.modelname = os.getenv("BASE_MODEL")
        self.router_llm = ChatOpenAI(model=self.modelname).with_fallbacks([fallback_llm])

        # Shared components
        self.memorykey = os.getenv("MEMORY_KEY", "chat_history")
        self.emotion = EmotionClass(model=self.modelname)
        self.memory = MemoryClass(memorykey=self.memorykey, model=self.modelname)

        # Build specialized agents with restricted toolsets
        self.executors: Dict[str, AgentExecutor] = {
            "rag": self._build_agent_executor(
                tools=[get_info_from_local, web_search],
                name="RAGAgent",
            ),
            "calendar": self._build_agent_executor(
                tools=[checkSchedule, SetSchedule, SearchSchedule, ModifySchedule, DelSchedule, ConfirmDelSchedule, create_todo],
                name="CalendarAgent",
            ),
            "general": self._build_agent_executor(
                tools=[web_search, create_todo, get_info_from_local],
                name="GeneralAgent",
            ),
        }

    def _build_agent_executor(self, tools, name: str) -> AgentExecutor:
        chatmodel = self.router_llm
        # initial neutral feeling; will be updated per run
        prompt = PromptClass(memorykey=self.memorykey, feeling={"feeling": "default", "score": 5}).Prompt_Structure()

        agent = create_tool_calling_agent(
            chatmodel,
            tools,
            prompt,
        )
        executor = AgentExecutor(
            agent=agent,
            tools=tools,
            memory=self.memory.set_memory(),
            verbose=True,
        ).configurable_fields(
            memory=ConfigurableField(
                id=f"{name}_memory",
                name=f"{name} Memory",
                description="The memory of the agent",
            )
        )
        return executor

    def _route(self, text: str) -> RouteDecision:
        schema = RouteDecision.model_json_schema()
        llm = self.router_llm.with_structured_output(schema)
        instruction = (
            "You are a router deciding which expert agent should handle the user's request.\n"
            "- Choose 'calendar' for schedule, event, meeting, busy/free, create/modify/delete calendar items.\n"
            "- Choose 'rag' for knowledge Q&A that should use the local vector DB or when the user asks domain questions, docs, or how-to.\n"
            "- Choose 'general' for chit-chat, generic assistance, or when unclear. Only pick one."
        )
        res = llm.invoke({
            "input": f"User message: {text}\nReturn your decision.",
            "system": instruction,
        })
        # with_structured_output returns a dict adhering to schema
        try:
            return RouteDecision(**res)
        except Exception:
            return RouteDecision(agent="general", reason="fallback: parsing error")

    def run(self, input: str, user_id: str = None):
        # Sense emotion and update prompt contexts for all executors
        feeling = self.emotion.Emotion_Sensing(input) or {"feeling": "default", "score": 5}
        # Rebuild prompts per executor to inject latest feeling
        for key, executor in self.executors.items():
            prompt = PromptClass(memorykey=self.memorykey, feeling=feeling).Prompt_Structure()
            # Recreate the underlying agent for updated prompt
            tools = executor.tools
            chatmodel = self.router_llm
            agent = create_tool_calling_agent(chatmodel, tools, prompt)
            self.executors[key] = AgentExecutor(
                agent=agent,
                tools=tools,
                memory=self.memory.set_memory(session_id=user_id),
                verbose=True,
            ).configurable_fields(
                memory=ConfigurableField(
                    id=f"{key}_memory",
                    name=f"{key} Memory",
                    description="The memory of the agent",
                )
            )

        decision = self._route(input)
        chosen = decision.agent
        executor = self.executors.get(chosen, self.executors["general"]) 
        res = executor.with_config({
            f"{chosen}_memory": self.memory.set_memory(session_id=user_id)
        }).invoke({"input": input})
        # augment output with minimal trace of decision
        if isinstance(res, dict):
            res.setdefault("meta", {})
            res["meta"]["routed_to"] = chosen
            res["meta"]["route_reason"] = decision.reason
        return res


