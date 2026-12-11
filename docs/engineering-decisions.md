# Engineering decision notes

These notes describe the implementation in this repository as of the submission check. They distinguish current behavior from work that is still future work.

## Runtime and framework choices

### FastAPI and Python

The backend uses FastAPI because the product needs a small JSON/file API and typed request/response validation. Python keeps transcript parsing, SQLAlchemy, FAISS, and the OpenAI SDK in one runtime. It is one application process with modular routes/services, not a service mesh.

### FAISS rather than a hosted vector service

FAISS keeps the first version inexpensive and local, and its index can be persisted as a file. PostgreSQL remains authoritative for transcript metadata and valid IDs; meeting filtering is translated into allowed FAISS IDs before hits are resolved. This is appropriate for a small single-instance evaluation. It does not provide distributed coordination, tenancy, or managed backups by itself.

### OpenAI embeddings and GPT

`text-embedding-3-small` is the configured embedding model for both transcript chunks and user queries. One server-side `OPENAI_API_KEY` is used by the backend. `OPENAI_ANALYSIS_MODEL` selects the GPT model for summary extraction and chat (default `gpt-4o-mini`). This avoids shipping a credential to the browser and keeps the model choice in environment configuration.

## Transcript representation

The parser stores the original UTF-8 transcript and creates ordered `TranscriptSegment` rows. Chunking keeps complete segments intact when possible; a long segment is divided at word boundaries. Chunks retain `meeting_id`, `chunk_index`, time range, speaker list, and source segment indexes. Embeddings are generated from the rendered speaker/timestamp text, so retrieval content and database attribution refer to the same transcript.

Overlap is measured in whole rendered pieces. This preserves segment context, but the actual overlap can exceed the configured character target by one piece. The current defaults are 1,800 characters per chunk and 200 characters of overlap.

## Hallucination and citation controls

The analysis prompt asks for explicit decisions and commitments only. Pydantic validates the returned JSON fields. Owners and due dates are nullable; ambiguous relative dates are instructed to remain null. Analysis status and errors are stored so failures can be retried without losing an indexed transcript.

For RAG, the service retrieves at most eight chunks and drops scores below `0.2`. GPT receives the retrieved source excerpts, not an unrestricted database query. It is told to distinguish suggestions from confirmed decisions and to state when sources do not answer the question. This is a prompt-level control; the answer text is not independently checked for factual entailment.

Citation metadata is reconstructed from PostgreSQL transcript segments referenced by the retrieved chunks. This gives the UI the original speaker, timestamp, and excerpt. Source timestamps are checked against stored segments and emitted source IDs are restricted to those returned with the response. These checks make citations traceable; they do not prove that every generated sentence is correct.

FAISS stores only normalized vectors and numeric IDs. An ID is mapped back to `TranscriptChunk`, then to its source segment rows. Meeting-specific retrieval supplies a database-derived allowlist. The current fixed score threshold is a starting point, not a benchmarked relevance boundary.

## AI-assisted development and verification record

Codex was used to inspect the existing code, implement focused backend/frontend changes, create tests, and prepare these documents. The implementation was checked against repository tests and build/configuration commands rather than treated as correct merely because AI generated it.

Current verification evidence:

- Backend suite: **31 tests passed** after the final upload-to-chat integration test (mocked GPT/embeddings; SQLite; local FAISS).
- Frontend `npm run typecheck` and `npm run build`: passed. The Next.js build reports an unrelated multiple-lockfiles workspace-root warning.
- `docker compose config --quiet`: passed with a throwaway validation password; no services were started by that command.
- Alembic history and offline PostgreSQL SQL generation: passed; no live database was connected.
- A mocked API integration test uploads a transcript, checks the stored source and parsed timestamps, verifies a FAISS ID and generated intelligence, asks a meeting-scoped question, and checks the citation against the stored speaker/timestamp/excerpt.

Code paths and request/response schemas were inspected. No live PostgreSQL/OpenAI credentials were present, so no real provider response, production database migration, or live browser citation click-through is claimed as manually verified. The demo guide includes the remaining human-operated checks.

## Improvements with more development time

1. Run a staging test against managed PostgreSQL and real OpenAI, with an approved transcript and cost/latency capture.
2. Build a small reviewed question/answer set to tune the similarity cutoff and measure citation coverage and answer faithfulness.
3. Add authentication, tenant-aware meeting authorization, retention controls, and audit logging before storing customer transcripts.
4. Persist source files in managed object storage and add checksums/retention policy rather than relying on the database copy alone.
5. Move slow ingestion and GPT analysis to a durable job queue only when request latency/load requires it; keep status/retry idempotent.
6. Coordinate FAISS updates and backups for multiple API replicas, or migrate to a managed vector service if operational requirements justify it.
7. Replace illustrative dashboard/action-item data with API-backed analytics and persisted task status.
