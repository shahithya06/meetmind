# MeetMind — Meeting Intelligence Workspace

> **Every conversation. Every decision. Every action — connected.**

MeetMind is a full-stack conversational AI application that turns meeting transcripts into structured, searchable knowledge. Upload a transcript, review its summary and decisions, track action items, and ask questions across meetings with answers grounded in the original conversation.

## Table of Contents

- [Overview](#overview)
- [Key Features](#key-features)
- [Screenshots](#screenshots)
- [Architecture](#architecture)
- [Technology Stack](#technology-stack)
- [Getting Started](#getting-started)
- [Configuration](#configuration)
- [How RAG Works](#how-rag-works)
- [Key Engineering Decisions](#key-engineering-decisions)
- [Engineering Standards](#engineering-standards)
- [AI-Assisted Development](#ai-assisted-development)
- [Productionisation](#productionisation)
- [Limitations](#limitations)
- [Roadmap](#roadmap)
- [Author](#author)

---

## Overview

Meeting discussions often contain important decisions, responsibilities, deadlines, and context that become difficult to retrieve after the meeting.

MeetMind addresses this by converting timestamped meeting transcripts into structured meeting intelligence and making that information accessible through a conversational interface.

This project was built as a practical exploration of retrieval-augmented generation (RAG), structured LLM outputs, full-stack application design, and grounded conversational AI.

**Selected assignment:** Option 3 — Meeting Intelligence System.

## Key Features

- **Transcript Upload:** Upload `.txt` meeting transcripts containing speaker labels and timestamps.
- **Meeting Intelligence:** Generate meeting summaries, key topics, decisions, and action items.
- **Action Tracking:** Extract action items with assigned owners and deadlines where available.
- **Conversational Assistant:** Ask questions about one meeting or across the meeting collection.
- **Grounded Answers:** Retrieve relevant transcript passages before generating an answer.
- **Source Citations:** Display meeting title, speaker, timestamp, and supporting transcript excerpts.
- **Transcript Navigation:** Navigate from a citation to the corresponding transcript location.
- **Meeting Workspace:** Review summaries, discussions, decisions, and action items in one interface.

## Screenshots

Add your application screenshots to the repository under `docs/screenshots/`.

| Dashboard | Meeting Workspace |
|---|---|
| ![MeetMind Dashboard](docs/screenshots/dashboard.png) | ![Meeting Workspace](docs/screenshots/meeting-workspace.png) |

| AI Assistant |
|---|
| ![MeetMind Assistant](docs/screenshots/assistant.png) |

## Architecture

MeetMind follows a straightforward separation of responsibilities:

- **Next.js frontend:** User interface, meeting workspace, transcript views, and conversational experience.
- **FastAPI backend:** API endpoints, application logic, ingestion, analysis, and retrieval.
- **PostgreSQL:** Persistent storage for meetings, original transcripts, parsed segments, chunks, and structured intelligence.
- **FAISS:** Vector similarity search over transcript chunks.
- **OpenAI:** Embeddings and LLM-powered meeting analysis and question answering.

### High-level flow

```mermaid
flowchart TD
    A[Transcript Upload] --> B[FastAPI Backend]
    B --> C[Transcript Parsing]
    C --> D[Chunking]
    D --> E[OpenAI Embeddings]
    E --> F[FAISS Vector Index]
    C --> G[(PostgreSQL)]
    D --> G
    B --> H[Meeting Intelligence]
    H --> I[LLM Analysis]
    I --> G

    J[User Question] --> K[Retrieval Service]
    K --> F
    K --> G
    G --> L[Relevant Transcript Context]
    L --> M[LLM Answer Generation]
    M --> N[Answer with Citations]
```

PostgreSQL remains the source of truth. FAISS is used for vector retrieval, while transcript content and metadata are persisted separately.

## Technology Stack

| Layer | Technology |
|---|---|
| Frontend | Next.js, TypeScript |
| Styling | Tailwind CSS, shadcn/ui |
| Backend | Python, FastAPI |
| Database | PostgreSQL |
| ORM | SQLAlchemy |
| Migrations | Alembic |
| Vector Search | FAISS (`faiss-cpu`) |
| Embeddings | OpenAI `text-embedding-3-small` |
| LLM | OpenAI GPT (`gpt-4o-mini` by default) |
| Validation | Pydantic |
| Containerisation | Docker, Docker Compose |

## Getting Started

### Prerequisites

- Python 3.11+
- Node.js and npm
- Docker Desktop with Docker Compose
- OpenAI API key
- Git

### 1. Clone the repository

```bash
git clone https://github.com/YOUR_GITHUB_USERNAME/meetmind-meeting-intelligence.git
cd meetmind-meeting-intelligence
```

### 2. Configure environment variables

Create your environment file using the provided example:

```bash
cp .env.example .env
```

On Windows PowerShell, you can use:

```powershell
Copy-Item .env.example .env
```

Add your OpenAI API key and verify the database configuration.

### 3. Start the application

Using Docker Compose:

```bash
docker compose up --build
```

If the database migration is not automatically executed by the application startup, run:

```bash
docker compose exec backend alembic upgrade head
```

### 4. Access the application

The default local development URLs are:

- Frontend: `http://localhost:3000`
- Backend API: `http://localhost:8000`
- API documentation: `http://localhost:8000/docs`

Check the actual port mappings in `docker-compose.yml` if your local configuration differs.

### Running components separately

For local development without Docker, install backend dependencies from the backend project directory and start the FastAPI application using its configured entry point. Install frontend dependencies from the frontend directory with `npm install`, then run `npm run dev`.

Refer to the project configuration files for the exact dependency and startup commands.

## Configuration

The backend uses environment variables for application and service configuration.

| Variable | Description |
|---|---|
| `OPENAI_API_KEY` | OpenAI API key used for embeddings and LLM requests |
| `OPENAI_ANALYSIS_MODEL` | Model used for meeting analysis and answer generation |
| `DATABASE_URL` | PostgreSQL connection string |

Example:

```env
OPENAI_API_KEY=your_openai_api_key
OPENAI_ANALYSIS_MODEL=gpt-4o-mini
DATABASE_URL=postgresql://username:password@localhost:5432/meetmind
```

Use the actual variable names and defaults defined in `.env.example` and the backend settings module. Never commit API keys or production credentials.

## How RAG Works

MeetMind uses a direct retrieval-augmented generation pipeline without an additional orchestration framework.

### 1. Ingestion

The uploaded text transcript is parsed into speaker-labelled, timestamped segments.

### 2. Chunking

Parsed transcript content is grouped into chunks suitable for semantic retrieval. The original transcript and associated metadata remain available in PostgreSQL.

### 3. Embedding

Each chunk is converted into a vector using OpenAI's `text-embedding-3-small` embedding model.

### 4. Indexing

FAISS stores the vectors and supports similarity-based retrieval. PostgreSQL stores the corresponding transcript content and metadata.

### 5. Retrieval

When a user asks a question:

1. The question is converted into an embedding.
2. FAISS retrieves relevant chunks.
3. Low-similarity results are filtered.
4. Retrieved chunk references are resolved against PostgreSQL.
5. Relevant transcript excerpts are passed to the LLM as context.

Retrieval can operate across all meetings or within a selected meeting.

### 6. Answer Generation

The LLM is instructed to answer using the retrieved transcript context. The response includes supporting citations with meeting information, speaker details, timestamps, and excerpts.

If the retrieved information does not support an answer, the assistant should avoid presenting an unsupported claim.

### Why this approach?

The priority was to build an understandable and testable RAG pipeline rather than introduce an orchestration framework for a relatively focused workflow.

## Key Engineering Decisions

| Decision | Reasoning |
|---|---|
| FastAPI | Lightweight Python API framework with clear request and response validation. |
| PostgreSQL | Reliable persistence for original transcripts, metadata, and structured meeting information. |
| FAISS | A simple local vector index suitable for demonstrating semantic retrieval without introducing another database service. |
| OpenAI embeddings | A practical embedding option for semantic search over meeting content. |
| GPT-4o-mini | A cost-conscious model choice for structured analysis and conversational responses. |
| Pydantic structured outputs | Helps validate extracted summaries, decisions, and action items before persistence. |
| Direct RAG pipeline | Keeps ingestion, retrieval, context construction, and generation explicit and easy to inspect. |
| Source citations | Makes generated answers easier to verify against the original meeting discussion. |

### Choices considered

An orchestration framework such as LangChain or LangGraph could provide reusable abstractions for more complex workflows. I chose not to introduce either because the current application has a relatively linear ingestion and retrieval process.

Similarly, PostgreSQL and FAISS were chosen to keep persistence and vector search responsibilities clear without adding an independently operated vector database.

## Engineering Standards

The implementation prioritises:

- Separation of API routes, schemas, database models, and service logic.
- Pydantic validation for API payloads and structured LLM output.
- Database migrations through Alembic.
- Server-side handling of API credentials.
- Automated backend tests for core application services and API behaviour.
- Frontend TypeScript checks and production builds.
- Loading, error, and empty states in the user interface.
- A persistent source of truth for transcript data.
- Explicit retrieval and citation handling rather than relying on generated answers alone.

### Deliberate trade-offs

This is a focused take-home implementation, not a fully production-hardened enterprise platform. Authentication, advanced access control, distributed background processing, persistent chat history, and comprehensive production observability are not treated as completed features.

## AI-Assisted Development

Codex was used as an AI coding assistant during development.

The development process was organised into focused stages:

1. Establish the project structure and application foundation.
2. Build the frontend workspace and core navigation.
3. Implement transcript ingestion and persistence.
4. Add structured meeting intelligence.
5. Implement conversational retrieval and citations.
6. Verify the application, refine documentation, and review the final experience.

AI-generated code was treated as a starting point rather than automatically accepted. The implementation was reviewed through code inspection, tests, type checks, and production builds.

**My approach to AI-assisted development:**

- Define the expected behaviour before asking for implementation.
- Keep tasks small and scoped to specific components or workflows.
- Reuse existing services and models instead of duplicating logic.
- Avoid adding dependencies without a clear requirement.
- Review generated code and validate important behaviour.
- Prefer a working, maintainable implementation over unnecessary abstraction.

## Productionisation

To take MeetMind beyond a local demonstration, I would prioritise the following:

### Infrastructure

- Deploy the frontend and backend to a cloud platform such as AWS, GCP, or Azure.
- Use managed PostgreSQL for reliable database operations.
- Move transcript and file storage to object storage.
- Replace the local FAISS persistence approach with a durable, scalable vector retrieval strategy appropriate to expected workload.
- Containerise and deploy services with environment-specific configuration.

### Reliability and scalability

- Introduce background job processing for large transcript ingestion and analysis.
- Add retry policies, idempotent processing, and failure recovery.
- Add database connection pooling, backups, and migration controls.
- Introduce horizontal scaling for stateless API services.
- Implement rate limiting and resource limits for uploads and LLM requests.

### Security

- Add authentication and role-based access control.
- Isolate meeting data by organisation and user.
- Protect stored transcripts and secrets.
- Add audit logging and retention policies.
- Apply appropriate privacy and data-handling controls for meeting content.

### Quality and observability

- Track ingestion and analysis failures.
- Monitor API latency, retrieval performance, and LLM usage.
- Add structured logs and distributed tracing.
- Evaluate retrieval relevance and answer faithfulness against a curated test dataset.
- Monitor citation correctness and unsupported-answer behaviour.

## Limitations

The current implementation intentionally focuses on the core meeting intelligence workflow.

- Transcript ingestion currently focuses on text files with speaker labels and timestamps.
- Voice-to-transcript capability is not implemented.
- Chat conversation history is maintained by the frontend session rather than persisted as a long-term conversation record.
- FAISS is used as a local vector search component, not a distributed vector infrastructure.
- Live production credentials and cloud deployment require separate configuration and verification.
- Authentication, multi-tenant isolation, and enterprise access controls remain future work.

## Roadmap

- [ ] Audio and video transcription.
- [ ] Persistent conversation history.
- [ ] Meeting-level and organisation-level access controls.
- [ ] Background processing for large transcripts.
- [ ] Improved retrieval evaluation and answer-quality metrics.
- [ ] Calendar and meeting-platform integrations.
- [ ] Cloud deployment with production monitoring.

## Author

**Shahithya Natarajan**  
AI Engineer | Full-Stack AI Applications | Generative AI & RAG

- GitHub: [github.com/shahithya06](https://github.com/shahithya06)
- LinkedIn: [Shahithya Natarajan](https://www.linkedin.com/in/shahithya-natarajan-0n6o2v0/)

For questions, feedback, or collaboration, feel free to connect through GitHub or LinkedIn.

## Acknowledgements

- [OpenAI](https://openai.com/) — Embeddings and language models.
- [FAISS](https://github.com/facebookresearch/faiss) — Vector similarity search.
- [FastAPI](https://fastapi.tiangolo.com/) — Backend API framework.
- [Next.js](https://nextjs.org/) — Frontend framework.
- [PostgreSQL](https://www.postgresql.org/) — Relational data storage.

---

**Built as part of the Newpage.io Forward Deployed Engineer take-home assignment.**