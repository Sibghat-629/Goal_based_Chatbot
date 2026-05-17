"""
NexusAI Knowledge Service - Advanced RAG & Document Intelligence
"""
import os
from typing import List
from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_openai import OpenAIEmbeddings
from langchain_community.vectorstores import FAISS
from app.core.config import get_settings

settings = get_settings()

class KnowledgeService:
    def __init__(self):
        self.embeddings = OpenAIEmbeddings(api_key=settings.OPENAI_API_KEY)
        self.db_path = "vector_store"
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=1000,
            chunk_overlap=100
        )

    async def ingest_pdf(self, file_path: str):
        """Load, Split, and Embed a PDF file"""
        loader = PyPDFLoader(file_path)
        docs = loader.load()
        chunks = self.text_splitter.split_documents(docs)
        
        if os.path.exists(self.db_path):
            vector_db = FAISS.load_local(self.db_path, self.embeddings, allow_dangerous_deserialization=True)
            vector_db.add_documents(chunks)
        else:
            vector_db = FAISS.from_documents(chunks, self.embeddings)
            
        vector_db.save_local(self.db_path)
        return len(chunks)

    def search_knowledge(self, query: str, k: int = 3):
        """Search for relevant context"""
        if not os.path.exists(self.db_path):
            return ""
        
        vector_db = FAISS.load_local(self.db_path, self.embeddings, allow_dangerous_deserialization=True)
        results = vector_db.similarity_search(query, k=k)
        
        context = "\n\n".join([doc.page_content for doc in results])
        return context
