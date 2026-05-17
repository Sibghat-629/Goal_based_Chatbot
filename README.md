# 🧠 NexusAI 2.0: Goal-Based Agentic Chatbot Platform

An enterprise-grade, autonomous, goal-oriented chatbot platform. Powered by **LangGraph**, **FastAPI (SQLite Edition)**, and a modern **React + Tailwind CSS** dashboard. This platform remembers user interactions, generates structured execution strategies, tracks real-time costs, and supports dynamic document intelligence (RAG).

---

> [!NOTE]
> **Architectural Evolution**: This repository was migrated from its original PostgreSQL and Gradio-based model to a lightweight, zero-configuration **SQLite & LangGraph** architecture. This provides instant out-of-the-box local execution while introducing advanced agentic multi-node reasoning, vector-backed RAG, and an executive dashboard.

---

## 🚀 Key Features

*   **🧠 Goal-Based Agentic Planning**: Guided by a strict, state-of-the-art system prompt, the agent translates broad user intentions (e.g., *"I want to learn data science in 6 months"*) into concrete **Milestones**, **Immediate Action Steps**, **Blocker Analysis**, and **Clear Next Actions**.
*   **🔍 Multi-Node Agent Reasoning (LangGraph)**: In *Research Mode*, the conversation is routed through an advanced LangGraph state machine:
    $$\text{Retrieve} \longrightarrow \text{Generate} \longrightarrow \text{Verify (Self-Critique)} \longrightarrow \text{Refine}$$
    This guarantees verified responses, minimizing hallucinations.
*   **💾 Zero-Configuration Local Persistence**: All user accounts, multi-conversation histories, and agent state checkpoints are persisted in a lightweight, file-based SQLite database (`chatdb.sqlite`) via SQLAlchemy and `aiosqlite`.
*   **📄 Dynamic Document RAG (FAISS & OpenAI)**: Upload PDFs dynamically via the dashboard to parse, chunk (Recursive Character Splitter), embed (OpenAI Embeddings), and store them in a local **FAISS Vector Database** for instant context-augmented searches.
*   **📊 Cost & Observability Dashboard**: Tracks input/output token usage in real-time via `tiktoken`, displays exact USD transaction costs, and supports comprehensive tracing with **LangSmith Observability**.
*   **💻 Premium Glassmorphism UI**: A gorgeous, fully responsive React + Tailwind CSS dashboard with conversation sidebar, RAG upload center, real-time stats tracker, and smooth streaming responses.

---

## 🛠️ Tech Stack

| Backend | Frontend | Data & Observability |
| :--- | :--- | :--- |
| **FastAPI** (Python 3.10+) | **React 18** (Vite) | **SQLite** & SQLAlchemy |
| **LangGraph** (Agentic State) | **Tailwind CSS** (Vite Plugin) | **FAISS Vector Store** |
| **LangChain Core** & OpenAI | Lucide Icons & Custom Styles | **LangSmith** & Tiktoken |

---

## 📂 Project Architecture

```plaintext
Goal_based_Chatbot/
├── app/                        # FastAPI Backend Application
│   ├── core/                   # System Core Configuration
│   │   ├── config.py           # Pydantic Settings (FastAPI & OpenAI)
│   │   └── database.py         # SQLAlchemy & SQLite Engine Pool
│   ├── models/                 # Database Schema Declarations
│   │   └── models.py           # User, Conversation, & Message Models
│   ├── services/               # Core Business Logic Services
│   │   ├── chat_service.py     # SQLite Chat History & Streaming Engine
│   │   ├── graph_service.py    # LangGraph State Workflow (Research Mode)
│   │   ├── knowledge_service.py# PDF Extraction, Chunking & FAISS Vector RAG
│   │   └── token_service.py    # Tiktoken Count & HSL Cost Calculations
│   └── main.py                 # FastAPI Router & Endpoint Definitions
├── frontend/                   # React + Vite UI Dashboard
│   ├── src/                    # Source Code
│   │   ├── App.jsx             # Core Dashboard and Interface Components
│   │   └── index.css           # Styling Architecture
│   └── package.json            # Node Dependencies & Commands
├── requirements.txt            # Python Dependencies
├── run.py                      # Dev Server Startup Script
└── chatdb.sqlite               # Local Auto-Generated Database
```

---

## ⚙️ Setup & Installation

### Prerequisites
*   **Python 3.10+**
*   **Node.js 18+**
*   **OpenAI API Key**

---

### Step 1: Clone the Repository
```bash
git clone https://github.com/Sibghat-629/Goal_based_Chatbot.git
cd Goal_based_Chatbot
```

### Step 2: Configure Backend & Environment
1. Create a Python Virtual Environment:
   ```bash
   python -m venv .venv
   # Windows Activation
   .venv\Scripts\activate
   # macOS/Linux Activation
   source .venv/bin/activate
   ```
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Create a `.env` file in the root directory:
   ```env
   # --- App Settings ---
   APP_NAME=NexusAI
   DEBUG=True
   SECRET_KEY=nexusai-secret-key-change-in-production

   # --- OpenAI Settings ---
   OPENAI_API_KEY=your_openai_api_key_here
   OPENAI_MODEL=gpt-4o

   # --- SQLite Database Settings ---
   SQLITE_DB_PATH=chatdb.sqlite

   # --- LangSmith Observability (Optional) ---
   LANGCHAIN_TRACING_V2=true
   LANGCHAIN_ENDPOINT=https://api.smith.langchain.com
   LANGCHAIN_API_KEY=your_langsmith_api_key
   LANGCHAIN_PROJECT=NexusAI-Enterprise

   # --- Cost Tracking (USD per 1M tokens) ---
   INPUT_COST_1M=2.50
   OUTPUT_COST_1M=10.00
   ```

### Step 3: Run the Backend
Launch the FastAPI development server:
```bash
python run.py
```
> [!TIP]
> The backend automatically initializes your SQLite database (`chatdb.sqlite`) and runs on [http://localhost:8000](http://localhost:8000). You can inspect interactive API documentation at [http://localhost:8000/docs](http://localhost:8000/docs).

---

### Step 4: Configure & Run Frontend Dashboard
1. Navigate to the frontend directory:
   ```bash
   cd frontend
   ```
2. Install npm dependencies:
   ```bash
   npm install
   ```
3. Start the Vite React development server:
   ```bash
   npm run dev
   ```
4. Open your browser and navigate to the local server port provided by Vite (usually [http://localhost:5173](http://localhost:5173)).

---

## 📡 API Endpoints Reference

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/` | Root health-check / app status. |
| `POST`| `/users` | Login, get, or register a username. |
| `GET` | `/conversations/{username}` | Fetch all conversational logs associated with a user. |
| `POST`| `/conversations` | Establish a new conversation thread with custom prompts. |
| `POST`| `/chat` | **Streaming Endpoint**—Processes agent responses and LangGraph thoughts. |
| `GET` | `/history/{conversation_id}` | Retrieve message list for a specific conversation session. |
| `POST`| `/upload-knowledge` | Uploads a PDF to FAISS vector store. |
| `GET` | `/stats/{username}` | Get total cumulative tokens processed and USD cost incurred. |

---

## 🔍 LangGraph Workflow Detail
When **Research Mode** is active, standard chats switch to a highly structured multi-node state graph to improve factual verification:

```mermaid
graph TD
    A[User Request] --> B(retrieve: RAG Vector Store)
    B --> C(generate: Initial Draft)
    C --> D{should_verify: Research Mode?}
    D -- Yes --> E(verify: Critique & Fact-Check)
    E --> F(refine: Polish & Correct)
    F --> G[Streaming Response output]
    D -- No --> G
```

1.  **Retrieve Node**: Semantic similarity search of local vector stores for PDF-uploaded contextual details.
2.  **Generate Node**: Builds a comprehensive draft answer blending system prompts, dynamic memory, and retrieved vector blocks.
3.  **Verify Node**: Uses a zero-temperature verifier LLM to critique findings, detect potential contradictions, and list corrections.
4.  **Refine Node**: Merges original context, draft output, and factual critique to assemble the final response.

---

## 🤝 Contribution
Contributions are welcome! Please feel free to open issues or submit pull requests.

## 📄 License
This project is licensed under the MIT License - see the `LICENSE` file for details.
