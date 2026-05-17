"""
NexusAI LangGraph Service - Advanced Agentic Workflows
"""
from typing import TypedDict, List, Annotated, Sequence
import operator
from langchain_core.messages import BaseMessage, HumanMessage, AIMessage, SystemMessage
from langchain_openai import ChatOpenAI
from langgraph.graph import StateGraph, END
from langgraph.checkpoint.memory import MemorySaver
from app.core.config import get_settings
from app.services.knowledge_service import KnowledgeService

settings = get_settings()

class AgentState(TypedDict):
    messages: Annotated[Sequence[BaseMessage], operator.add]
    research_mode: bool
    verification_count: int
    final_response: str
    context: str

class GraphService:
    def __init__(self):
        self.llm = ChatOpenAI(
            model=settings.OPENAI_MODEL,
            api_key=settings.OPENAI_API_KEY,
            temperature=0.3
        )
        self.verifier_llm = ChatOpenAI(
            model=settings.OPENAI_MODEL,
            api_key=settings.OPENAI_API_KEY,
            temperature=0
        )
        self.knowledge_service = KnowledgeService()
        self.memory = MemorySaver()
        self.workflow = self._build_graph()

    def _build_graph(self):
        workflow = StateGraph(AgentState)

        # Define nodes
        workflow.add_node("retrieve", self.retrieve_node)
        workflow.add_node("generate", self.generate_node)
        workflow.add_node("verify", self.verify_node)
        workflow.add_node("refine", self.refine_node)

        # Define edges
        workflow.set_entry_point("retrieve")
        workflow.add_edge("retrieve", "generate")
        
        workflow.add_conditional_edges(
            "generate",
            self.should_verify,
            {
                "verify": "verify",
                "end": END
            }
        )
        
        workflow.add_edge("verify", "refine")
        workflow.add_edge("refine", END)

        return workflow.compile(checkpointer=self.memory)

    async def retrieve_node(self, state: AgentState):
        query = state["messages"][-1].content
        context = self.knowledge_service.search_knowledge(query)
        return {"context": context}

    async def generate_node(self, state: AgentState):
        messages = list(state["messages"])
        if state.get("context"):
            system_msg = SystemMessage(content=f"Context from Knowledge Base:\n{state['context']}")
            messages.insert(0, system_msg)
            
        response = await self.llm.ainvoke(messages)
        return {"messages": [response], "final_response": response.content}

    def should_verify(self, state: AgentState):
        if state.get("research_mode") and state.get("verification_count", 0) < 1:
            return "verify"
        return "end"

    async def verify_node(self, state: AgentState):
        last_message = state["messages"][-1].content
        verification_prompt = (
            f"Review the following AI response for factual accuracy and logical consistency:\n\n{last_message}\n\n"
            "List any potential inaccuracies or improvements. If it is perfect, say 'Verified'."
        )
        verification_msg = [HumanMessage(content=verification_prompt)]
        critique = await self.verifier_llm.ainvoke(verification_msg)
        return {"messages": [critique], "verification_count": 1}

    async def refine_node(self, state: AgentState):
        original_query = state["messages"][0].content
        original_answer = state["messages"][-2].content
        critique = state["messages"][-1].content
        
        refinement_prompt = (
            f"Original Query: {original_query}\n"
            f"Draft Answer: {original_answer}\n"
            f"Critique: {critique}\n\n"
            "Produce a final, corrected, and polished version of the answer. "
            "Ensure all inaccuracies identified in the critique are fixed."
        )
        
        final_response = await self.llm.ainvoke([HumanMessage(content=refinement_prompt)])
        return {"messages": [final_response], "final_response": final_response.content}

    async def run(self, messages: List[BaseMessage], research_mode: bool = False, thread_id: str = "default"):
        initial_state = {
            "messages": messages,
            "research_mode": research_mode,
            "verification_count": 0,
            "final_response": ""
        }
        config = {"configurable": {"thread_id": thread_id}}
        final_state = await self.workflow.ainvoke(initial_state, config=config)
        return final_state["final_response"]
