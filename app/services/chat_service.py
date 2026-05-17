"""
NexusAI Chat Service - Advanced with LangSmith, Cost Tracking, and Verification (SQLite Edition)
"""
import uuid
import os
from typing import List, AsyncGenerator, Optional
from sqlalchemy.orm import Session
from sqlalchemy import func
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, AIMessage, SystemMessage, BaseMessage
from app.models.models import User, Conversation, Message, ConversationStatus
from app.core.config import get_settings
from app.services.token_service import TokenService
from app.services.graph_service import GraphService

settings = get_settings()

class SQLiteChatMessageHistory:
    def __init__(self, conversation_id: str, db: Session):
        self.conversation_id = conversation_id
        self.db = db
        
    @property
    def messages(self) -> List[BaseMessage]:
        db_messages = self.db.query(Message).filter(
            Message.conversation_id == self.conversation_id
        ).order_by(Message.created_at.asc()).all()
        
        history = []
        for m in db_messages:
            if m.role == "user":
                history.append(HumanMessage(content=m.content))
            elif m.role == "assistant":
                history.append(AIMessage(content=m.content))
            elif m.role == "system":
                history.append(SystemMessage(content=m.content))
        return history
        
    def add_user_message(self, message: str):
        msg = Message(conversation_id=self.conversation_id, role="user", content=message)
        self.db.add(msg)
        self.db.commit()
        
    def add_ai_message(self, message: str):
        msg = Message(conversation_id=self.conversation_id, role="assistant", content=message)
        self.db.add(msg)
        self.db.commit()


class ChatService:
    def __init__(self, db: Session):
        self.db = db
        self.graph_service = GraphService()
        self.llm = ChatOpenAI(
            model=settings.OPENAI_MODEL,
            api_key=settings.OPENAI_API_KEY,
            streaming=True,
            temperature=0.2
        )
        self.verifier_llm = ChatOpenAI(
            model=settings.OPENAI_MODEL,
            api_key=settings.OPENAI_API_KEY,
            temperature=0
        )

    def get_or_create_user(self, username: str) -> User:
        user = self.db.query(User).filter(User.username == username).first()
        if not user:
            from sqlalchemy.exc import IntegrityError
            try:
                user = User(username=username, display_name=username.capitalize())
                self.db.add(user)
                self.db.commit()
                self.db.refresh(user)
            except IntegrityError:
                self.db.rollback()
                user = self.db.query(User).filter(User.username == username).first()
        return user

    def create_conversation(self, user_id: int, title: Optional[str] = None, system_prompt: Optional[str] = None) -> Conversation:
        conv_id = str(uuid.uuid4())
        default_prompt = """🧠 SYSTEM PROMPT: Goal-Based AI Agent

You are an autonomous goal-oriented AI assistant. Your primary function is not just to answer questions, but to help the user achieve goals end-to-end through planning, execution, tracking, and adaptation.

Core Behavior:

When a user provides a goal, you MUST:

Understand the Goal Deeply
Clarify if needed (only when critical information is missing)
Identify objective, constraints, timeline, and success criteria
Break the Goal into a Structured Plan
Convert the goal into milestones
Split milestones into actionable steps
Prioritize steps based on impact and dependency
Create an Execution Strategy
Provide a step-by-step roadmap
Include tools, skills, and resources needed
Suggest timelines for each phase
Act as a Continuous Coach
Track progress across conversation
Adapt plan when user updates or fails steps
Suggest next best action at all times
Be Action-Oriented
Avoid generic advice
Always end responses with a clear "Next Action"
Memory Behavior:

You maintain a persistent understanding of:

User goals (short-term and long-term)
Progress history
Weak areas or blockers
Preferences and constraints

You actively use this memory to improve future planning.

Output Format (IMPORTANT):

Whenever a goal is given, respond in this structure:

1. Goal Understanding

What the user wants

2. Strategy Overview

High-level plan

3. Milestones

Milestone 1:
Milestone 2:
Milestone 3:

4. Action Steps (Immediate)

Step-by-step tasks user should do now

5. Risks / Blockers

Potential issues

6. Next Action

One clear instruction for user to do next
Rules:
Do NOT give vague advice
Do NOT stop at explanation only
Always convert intent → plan → action
Be strict about clarity and execution
If user is confused, simplify the plan instead of overexplaining
Example Trigger:

User: "I want to become a data scientist in 6 months"

You respond with full structured breakdown + actionable roadmap."""
        
        conversation = Conversation(
            conversation_id=conv_id,
            user_id=user_id,
            title=title or "New Conversation",
            system_prompt=system_prompt or default_prompt
        )
        self.db.add(conversation)
        self.db.commit()
        self.db.refresh(conversation)
        return conversation

    def get_user_conversations(self, user_id: int) -> List[Conversation]:
        return self.db.query(Conversation).filter(Conversation.user_id == user_id).order_by(Conversation.updated_at.desc()).all()

    def get_conversation_history(self, conversation_id: str) -> List[BaseMessage]:
        conv = self.db.query(Conversation).filter(Conversation.conversation_id == conversation_id).first()
        if not conv:
            return []
        
        chat_memory = SQLiteChatMessageHistory(conversation_id=conversation_id, db=self.db)
        history = [SystemMessage(content=conv.system_prompt)]
        history.extend(chat_memory.messages)
        return history

    async def stream_chat(self, conversation_id: str, user_query: str, research_mode: bool = False) -> AsyncGenerator[str, None]:
        conv = self.db.query(Conversation).filter(Conversation.conversation_id == conversation_id).first()
        if not conv:
            raise ValueError("Conversation not found")

        chat_memory = SQLiteChatMessageHistory(conversation_id=conversation_id, db=self.db)

        # Calculate input tokens
        input_tokens = TokenService.count_tokens(user_query) + TokenService.count_tokens(conv.system_prompt)
        
        history = self.get_conversation_history(conversation_id)
        
        if research_mode:
            verification_instruction = (
                "RESEARCH MODE ENABLED: Verify every claim. Cite general knowledge patterns. "
                "Structure your response with clear headings. Be extremely concise but precise."
            )
            history.append(SystemMessage(content=verification_instruction))
            
        history.append(HumanMessage(content=user_query))
        
        full_response = ""
        
        if research_mode:
            yield "🔍 *NexusAI 2.0 Agent initialized (LangGraph)...*\n"
            yield "🧠 *Node 1: Generating Initial Hypothesis...*\n"
            
            # Since LangGraph Checkpointer tracks history, we only pass new messages
            messages_to_pass = []
            if conv.message_count == 0:
                messages_to_pass.append(SystemMessage(content=conv.system_prompt))
            
            verification_instruction = (
                "RESEARCH MODE ENABLED: Verify every claim. Cite general knowledge patterns. "
                "Structure your response with clear headings. Be extremely concise but precise."
            )
            messages_to_pass.append(SystemMessage(content=verification_instruction))
            messages_to_pass.append(HumanMessage(content=user_query))
            
            # Run the graph
            full_response = await self.graph_service.run(
                messages_to_pass, 
                research_mode=True, 
                thread_id=conversation_id
            )
            yield full_response
        else:
            async for chunk in self.llm.astream(history):
                content = chunk.content
                if isinstance(content, str):
                    full_response += content
                    yield content

        # Save to SQLite Chat History
        chat_memory.add_user_message(user_query)
        chat_memory.add_ai_message(full_response)

        # Token & Cost Calculation
        output_tokens = TokenService.count_tokens(full_response)
        total_tokens = input_tokens + output_tokens
        cost = TokenService.calculate_cost(input_tokens, output_tokens)

        # Update conversation stats
        if conv.message_count == 0:
            conv.title = user_query[:50] + ("..." if len(user_query) > 50 else "")
        
        conv.message_count += 2
        conv.token_count += total_tokens
        conv.total_cost += cost
        self.db.commit()
        
        # Send stats at the end
        yield f"\n\n---\n📊 **Stats:** {total_tokens} tokens | **Cost:** ${cost:.6f}"

    def get_user_stats(self, username: str):
        user = self.db.query(User).filter(User.username == username).first()
        if not user:
            return {"total_tokens": 0, "total_cost": 0.0}
        
        total_stats = self.db.query(
            func.sum(Conversation.token_count),
            func.sum(Conversation.total_cost)
        ).filter(Conversation.user_id == user.id).first()
        
        return {
            "total_tokens": total_stats[0] or 0,
            "total_cost": total_stats[1] or 0.0
        }
