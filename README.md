# 📄 Document Q&A — AI-Powered Document Assistant

**Turn your documents into knowledge. Ask questions. Get intelligent answers.**

Document Q&A is a full-stack AI application that enables users to upload documents and interact with their content through natural-language conversations.

Built on **Retrieval-Augmented Generation (RAG)**, the application combines Google Gemini, ChromaDB, and FastAPI to retrieve relevant information and generate context-aware answers with source citations.

No login. No registration. Just upload, ask, and explore.

---

## ✨ Features

- **Multi-Format Document Support:** Upload PDF, DOCX, TXT, and Markdown files.
- **AI-Powered Q&A:** Ask natural-language questions about uploaded documents.
- **Retrieval-Augmented Generation:** Retrieve relevant document chunks before generating answers.
- **Semantic Search:** Find relevant information using vector similarity search.
- **Source Citations:** Display supporting document excerpts and page references where available.
- **Anonymous Sessions:** Start using the application without creating an account.
- **Session Isolation:** Keep documents and conversations separated between sessions.
- **Document Management:** Upload, view, and delete documents.
- **Session Cleanup:** Remove session documents, embeddings, and conversation history.
- **Asynchronous Backend:** Built with FastAPI and asynchronous database operations.
- **Dockerized Deployment:** Run the complete application using Docker Compose.

---

## 🛠️ Technology Stack

| Layer | Technology |
|---|---|
| Backend | Python 3.11+, FastAPI, Uvicorn |
| Frontend | React.js, Vite, JavaScript |
| Styling | Tailwind CSS |
| LLM | Google Gemini API |
| Embeddings | Google Gemini |
| Vector Database | ChromaDB |
| Relational Database | PostgreSQL 16 |
| ORM | SQLAlchemy 2.0 |
| Database Migrations | Alembic |
| Async Database Driver | asyncpg |
| Document Parsing | pypdf, python-docx |
| Deployment | Docker, Docker Compose, Nginx |
| Testing | Pytest |

---

## 🏗️ System Architecture

The application follows a modular architecture that separates document ingestion, embedding generation, vector retrieval, metadata persistence, and AI response generation.

### 1. Document Ingestion Pipeline

1. **Upload:** Users upload PDF, DOCX, TXT, or Markdown files.
2. **Text Extraction:** FastAPI extracts document content using format-specific parsers.
3. **Chunking:** Extracted text is divided into smaller overlapping chunks.
4. **Embedding Generation:** Google Gemini generates vector embeddings for each chunk.
5. **Vector Storage:** Chunks and embeddings are stored in ChromaDB.
6. **Metadata Storage:** Document information and processing status are persisted in PostgreSQL.

### 2. Question Answering Pipeline

1. The user submits a natural-language question.
2. The backend generates an embedding for the query.
3. ChromaDB performs similarity search to retrieve relevant document chunks.
4. Retrieval is filtered using the current session ID.
5. Relevant context is assembled into a grounded prompt.
6. Google Gemini generates an answer using the retrieved content.
7. The application returns the answer with supporting source citations.

### Architecture Diagram

```text
                  USER
                    |
                    v
              React Frontend
                    |
                    v
               FastAPI API
                    |
           +--------+--------+
           |                 |
           v                 v
     Document Upload    User Question
           |                 |
           v                 v
     Text Extraction    Query Embedding
           |                 |
           v                 v
        Chunking        ChromaDB Search
           |                 |
           v                 v
    Gemini Embeddings  Relevant Chunks
           |                 |
           v                 v
        ChromaDB       Context Assembly
                             |
                             v
                         Gemini LLM
                             |
                             v
                      Answer + Citations
                             |
                             v
                       React Chat UI

              PostgreSQL
          Document & Chat Metadata
```

---

## 🔐 Anonymous Session Management

Document Q&A uses an ephemeral, session-based architecture to provide independent workspaces without requiring traditional user authentication.

### How It Works

- A unique UUID-based `session_id` is generated when the application loads.
- The session ID is maintained in frontend memory.
- API requests include the `X-Session-Id` HTTP header.
- PostgreSQL associates document and conversation records with the session.
- ChromaDB stores session identifiers in vector metadata.
- Similarity searches are filtered by the active session ID.
- Clearing a session removes its associated documents, vectors, and chat messages.

**Design principle:** Every visitor gets an independent workspace without the overhead of account registration.

> Note: Session isolation is an application-level data separation mechanism, not a replacement for production-grade authentication and authorization.

---

## 🗄️ Database Design

### PostgreSQL — Metadata Storage

PostgreSQL stores document information and conversation history.

**Documents Table**

| Field | Description |
|---|---|
| id | Unique document UUID |
| session_id | Anonymous session identifier |
| filename | Original document filename |
| file_type | PDF, DOCX, TXT, or MD |
| file_size | Uploaded document size |
| status | Processing, ready, or failed |
| error_message | Processing error details |
| chunk_count | Number of generated chunks |
| created_at | Document creation timestamp |

**Chat Messages Table**

| Field | Description |
|---|---|
| id | Unique message UUID |
| session_id | Anonymous session identifier |
| role | User or assistant |
| content | Message content |
| citations | Citation metadata stored as JSONB |
| created_at | Message timestamp |

### ChromaDB — Vector Storage

**Collection:** `document_chunks`

Each vector record contains:

- Document chunk text.
- Gemini-generated embedding.
- Session ID.
- Document ID.
- Original filename.
- Page number, where available.
- Chunk index.

Session-based metadata filtering ensures that retrieval is restricted to the active session.

---

## 🔌 REST API Endpoints

Base URL: `/api/v1`

| Method | Endpoint | Description |
|---|---|---|
| POST | `/documents/upload` | Upload and process documents |
| GET | `/documents` | List documents for the current session |
| DELETE | `/documents/{id}` | Delete a document |
| POST | `/chat/ask` | Ask questions about uploaded documents |
| DELETE | `/session` | Clear the current session |
| GET | `/health` | Check backend and database health |

### Session Header

Session-specific requests use the following HTTP header:

```http
X-Session-Id: <UUID>
```

---

## 📁 Project Structure

```text
Document_QnA/
│
├── backend/
│   ├── alembic/
│   ├── app/
│   │   ├── api/
│   │   │   ├── deps.py
│   │   │   └── v1/
│   │   │       ├── documents.py
│   │   │       ├── chat.py
│   │   │       └── health.py
│   │   │
│   │   ├── core/
│   │   │   ├── config.py
│   │   │   ├── database.py
│   │   │   └── chroma.py
│   │   │
│   │   ├── models/
│   │   ├── schemas/
│   │   ├── services/
│   │   │   ├── parser.py
│   │   │   ├── chunker.py
│   │   │   ├── llm.py
│   │   │   └── rag.py
│   │   │
│   │   └── main.py
│   │
│   ├── tests/
│   ├── Dockerfile
│   └── requirements.txt
│
├── frontend/
│   ├── src/
│   │   ├── api/
│   │   ├── components/
│   │   │   ├── Sidebar.jsx
│   │   │   ├── ChatWindow.jsx
│   │   │   └── CitationCard.jsx
│   │   ├── App.jsx
│   │   └── main.jsx
│   │
│   ├── Dockerfile
│   ├── nginx.conf
│   └── package.json
│
├── docker-compose.yml
├── .env.example
└── README.md
```

---

## 🚀 Getting Started

### Prerequisites

Ensure you have the following installed:

- Python 3.11 or higher
- Node.js and npm
- Docker and Docker Compose
- Google Gemini API key

### 1. Clone the Repository

```bash
git clone https://github.com/Kuska3/Document_QnA.git

cd Document_QnA
```

### 2. Configure Environment Variables

Create a local environment file:

```bash
cp .env.example .env
```

Configure your Google Gemini API key and other required settings according to `.env.example`.

```env
GEMINI_API_KEY=your_gemini_api_key
```

**Important:** Never commit your actual `.env` file or expose API credentials in the frontend.

### 3. Run with Docker Compose

Build and start the application:

```bash
docker compose up --build
```

Docker Compose starts the following services:

- PostgreSQL 16
- ChromaDB
- FastAPI Backend
- React Frontend with Nginx

Access the application using the frontend port configured in `docker-compose.yml`.

### 4. Access API Documentation

Once the backend is running:

```text
http://localhost:8000/docs
```

FastAPI provides interactive API documentation through Swagger UI.

### 5. Run Locally Without Docker (Optional)

**Backend**

```bash
cd backend

python -m venv venv
```

Activate the virtual environment.

Windows:

```bash
venv\Scripts\activate
```

Linux/macOS:

```bash
source venv/bin/activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Start the backend:

```bash
uvicorn app.main:app --reload
```

**Frontend**

```bash
cd frontend

npm install

npm run dev
```

For local development, configure the backend, database, and ChromaDB connection settings appropriately.

---

## 🧪 Testing & Verification

Run backend tests:

```bash
cd backend

pytest
```

Build the frontend:

```bash
cd frontend

npm run build
```

Validate Docker Compose:

```bash
docker compose config
```

The backend test suite is designed to cover document parsing, chunking, ingestion, question answering, and session cleanup using appropriate test configurations and mocked Gemini interactions.

---

## 🔒 Security & Privacy Considerations

- No user registration or account credentials are required.
- Session-based filtering separates document retrieval between application sessions.
- Gemini API credentials are maintained on the backend.
- Database credentials should be managed through environment variables.
- The application does not implement traditional user authentication.
- Production deployments should additionally implement secure session handling, upload validation, file size limits, rate limiting, and appropriate data retention policies.

---

## 🛣️ Future Enhancements

- [ ] Streaming AI responses.
- [ ] Hybrid search combining keyword and semantic retrieval.
- [ ] Reranking retrieved document chunks.
- [ ] Support for additional document formats.
- [ ] Improved document preview and navigation.
- [ ] Configurable chunking and retrieval strategies.
- [ ] Conversation export.
- [ ] Advanced logging and performance monitoring.
- [ ] Enhanced production-grade session security.

---

## 💡 Engineering Concepts Demonstrated

This project demonstrates practical implementation of:

- Retrieval-Augmented Generation (RAG).
- Large Language Model integration.
- Semantic search and vector embeddings.
- Asynchronous REST API development.
- Relational and vector database integration.
- Document parsing and text processing.
- Session-based data isolation.
- Database migrations and ORM design.
- Docker-based multi-service deployment.
- Automated backend testing.

---

## 📄 License

This project is licensed under **The Unlicense**.

This means the software is dedicated to the public domain to the extent permitted by applicable law. You are free to use, modify, distribute, and commercialize it without requiring permission.

See the [LICENSE](LICENSE) file for the complete license text.

---

## 👨‍💻 Author

**Kushagra Sharma**

- GitHub: [@Kuska3](https://github.com/Kuska3)
- Project: [Document_QnA](https://github.com/Kuska3/Document_QnA)

---

**Built with Python, FastAPI, React, Google Gemini, PostgreSQL, and ChromaDB.**

⭐ If you find this project useful, consider giving the repository a star!
