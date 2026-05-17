import asyncio
from app.core.database import SessionLocal
from app.services.chat_service import ChatService

async def main():
    db = SessionLocal()
    try:
        service = ChatService(db)
        user = service.get_or_create_user("admin")
        conv = service.create_conversation(user.id)
        
        # Message 1
        print("Sending message 1...")
        async for chunk in service.stream_chat(conv.conversation_id, "my name is testuser123"):
            pass
        
        # Message 2
        print("Sending message 2...")
        history = service.get_conversation_history(conv.conversation_id)
        print("History before msg 2:")
        for h in history:
            print(f"  {h.__class__.__name__}: {h.content}")
            
        print("AI response to msg 2:")
        async for chunk in service.stream_chat(conv.conversation_id, "what is my name?"):
            print(chunk, end="")
    finally:
        db.close()

if __name__ == "__main__":
    asyncio.run(main())
