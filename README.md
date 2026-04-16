# 🧠 Self-Evolving Enterprise Knowledge Intelligence System

A production-ready AI-powered enterprise knowledge platform built using **RAG + Agentic AI + Generative AI + Continuous Learning**.
The system allows organizations to upload documents and interact with them using natural language while continuously improving through usage.

---

# 🚀 Features

### 🔍 Retrieval-Augmented Generation (RAG)

* Multi-document ingestion (PDF, DOCX, CSV, TXT)
* Semantic search using embeddings
* Context-grounded responses
* Reduced hallucination

### 🤖 Conversational AI

* Natural language chat interface
* Follow-up question understanding
* Conversation memory
* LLM fallback for general queries

### 🧠 Intelligent Retrieval

* Vector search using Chroma DB
* Cosine similarity reranking
* Top-K retrieval optimization

### 👥 Role-Based Access

* HR Role → Upload & manage documents
* User Role → Query only
* JWT authentication

### 📄 Document Management

* Upload multiple documents
* Auto vector rebuild
* Metadata tracking
* PostgreSQL document registry

### 🗂 Persistent History

* Chat history saved in PostgreSQL
* User session tracking
* Query audit trail

---

# 🏗 System Architecture

Frontend (React)
→ FastAPI Backend
→ PostgreSQL (Users, History, Metadata)
→ Chroma DB (Vectors)
→ Ollama Embeddings
→ LLM (Groq)

---

# 🧰 Tech Stack

### Backend

* FastAPI
* LangChain
* SQLAlchemy
* JWT Authentication

### AI Components

* RAG Pipeline
* Ollama Embeddings (`nomic-embed-text`)
* Groq LLM (`qwen3-32b`)
* Cosine Similarity Reranking

### Database

* PostgreSQL
* Chroma Vector DB

### Frontend

* React
* TailwindCSS
* Axios

---

# 📂 Project Structure

LOKESH/

* api/

  * auth.py
  * rag.py
  * hr.py
* frontend/
* rag.py
* database.py
* model.py
* main.py
* requirements.txt

---

# ⚙️ Installation

## Clone Repository

git clone https://github.com/your-username/knowledge-ai.git
cd knowledge-ai

## Install Backend Dependencies

pip install -r requirements.txt

## Setup PostgreSQL

Create DB:
CREATE DATABASE knowledge_ai;

Update database.py:
DATABASE_URL = "postgresql://postgres:password@localhost:5432/knowledge_ai"

Create Tables:
python __init_db.py

## Insert Default Users

INSERT INTO users (username,password,role)
VALUES
('hr','hr123','hr'),
('user','user123','user');

## Start Backend

uvicorn main:app --reload

## Setup Ollama

ollama pull nomic-embed-text
ollama serve

## Start Frontend

cd frontend
npm install
npm run dev

---

# 🔑 Login Credentials

HR
Username: hr
Password: hr123

User
Username: user
Password: user123

---

# 💡 Example Queries

* What is the leave policy?
* Summarize the research paper
* Compare uploaded documents
* Show main points of the uploaded file

---

# 📜 License

MIT License

---

# 👨‍💻 Author

Yash Singh
AI/ML Engineer | RAG Systems | Generative AI
