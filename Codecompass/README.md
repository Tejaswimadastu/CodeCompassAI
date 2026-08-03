# CodeCompass AI 🧭

CodeCompass AI is an advanced Full-Stack SaaS application that serves as an intelligent codebase navigator and assistant. It parses structural source code, generates high-quality semantic embeddings of code elements (classes, functions, files), indexes them using a vector search database (FAISS), and exposes a Retrieval-Augmented Generation (RAG) chatbot and static analysis tools.

---

## 🛠️ Tech Stack

- **Frontend**: React 19, TypeScript, Vite, Tailwind CSS, shadcn/ui, TanStack Query, Zustand, Recharts, Framer Motion
- **Backend**: FastAPI, Python 3.13, SQLAlchemy, Alembic, Pydantic, JWT Authentication, OAuth (Google Login)
- **Database**: Supabase PostgreSQL / Local PostgreSQL (Docker)
- **AI Stack**: LangChain, FAISS (Vector DB), tree-sitter (AST parsing), Gemini/OpenAI/Claude (configurable LLM)
- **DevOps**: Docker, Docker Compose, GitHub Actions

---

## 📁 Repository Structure

```
CodeCompass/
├── frontend/                 # React 19 UI
├── backend/                  # FastAPI web server
│   └── app/
│       ├── api/              # Endpoints (Auth, Repos, Chats, Analytics)
│       ├── auth/             # JWT & OAuth logic
│       ├── database/         # Database connections
│       ├── models/           # DB tables (User, Repo, Chunk, Chat)
│       └── main.py           # Entrypoint
├── ai_engine/                # LLM integration & prompt templates
├── parser/                   # Tree-sitter AST parser & chunking
├── vector_store/             # FAISS index storage & similarity search
├── docker-compose.yml        # Multi-container local orchestration
└── README.md
```

---

## 🚀 Getting Started

### Prerequisites

- Docker and Docker Compose
- Python 3.12+ (if running locally without Docker)
- Node.js v20+ (if running locally without Docker)

### Run with Docker Compose

1. Clone the repository and navigate to the project root.
2. Edit the `.env` file and insert your API keys (e.g. `GEMINI_API_KEY` or `OPENAI_API_KEY`).
3. Run the following command:
   ```bash
   docker-compose up --build
   ```
4. Access the applications:
   - Frontend: `http://localhost:5173`
   - Backend Docs: `http://localhost:8000/docs`

### Run Locally (Manual)

#### 1. Backend Setup
1. Navigate to `backend/`
2. Create and activate a virtual environment:
   ```bash
   python -m venv .venv
   .venv\Scripts\activate
   ```
3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
4. Run migrations and start server:
   ```bash
   uvicorn app.main:app --reload
   ```

#### 2. Frontend Setup
1. Navigate to `frontend/`
2. Install dependencies:
   ```bash
   npm install
   ```
3. Run the development server:
   ```bash
   npm run dev
   ```
