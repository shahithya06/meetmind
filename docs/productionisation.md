# Productionisation notes

This document is a deployment plan only. No cloud resources or infrastructure code have been created.

## Shared production requirements

- Use private networking between the web/API and managed PostgreSQL. Enforce TLS at public ingress and use TLS for database connections where supported.
- Build immutable frontend/backend container images; pin and scan dependencies and images in CI.
- Apply Alembic migrations as a controlled deployment step, not independently from every API replica.
- Set resource limits and health/readiness probes. Keep application processes stateless except for FAISS index access until that storage model is upgraded.
- Put authentication and meeting-level authorization in front of all meeting, transcript, intelligence, deletion, and chat routes. Add tenant scoping to every database and retrieval query before multi-customer use.

## Cloud service mapping

| Concern | AWS option | GCP option | Azure option |
| --- | --- | --- | --- |
| Concern | AWS option | GCP option | Azure option |
| --- | --- | --- | --- |
| Next.js hosting | [Amplify Hosting (Next.js SSR)](https://docs.aws.amazon.com/amplify/hosting/userguide/ssr-amplify-support.html) or a container on ECS | [Firebase App Hosting](https://firebase.google.com/docs/app-hosting) or a Node container on [Cloud Run](https://docs.cloud.google.com/run/docs/integrate/using-gcp-services) | Next.js container on [Azure Container Apps](https://learn.microsoft.com/en-us/azure/container-apps/overview) behind Front Door |
| FastAPI container | [ECS Fargate](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/AWS_Fargate.html) behind ALB | [Cloud Run](https://docs.cloud.google.com/run/docs/configuring) | [Azure Container Apps](https://learn.microsoft.com/en-us/azure/container-apps/overview) |
| PostgreSQL | [RDS for PostgreSQL](https://aws.amazon.com/rds/postgresql/) | [Cloud SQL for PostgreSQL](https://docs.cloud.google.com/sql/docs/postgres) | [Azure Database for PostgreSQL Flexible Server](https://learn.microsoft.com/en-us/azure/postgresql/flexible-server/overview) |
| Secrets | [Secrets Manager](https://docs.aws.amazon.com/secretsmanager/latest/userguide/intro.html) + IAM roles | [Secret Manager](https://cloud.google.com/secret-manager/docs) + service accounts | [Key Vault](https://learn.microsoft.com/en-us/azure/key-vault/general/overview) + managed identity |
| Transcript object storage | [S3](https://docs.aws.amazon.com/AmazonS3/latest/userguide/Welcome.html) | [Cloud Storage](https://cloud.google.com/storage/docs/introduction) | [Blob Storage](https://learn.microsoft.com/en-us/azure/storage/blobs/storage-blobs-introduction) |
| Persistent shared filesystem for FAISS | [EFS](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/efs-volumes.html) | [Filestore](https://cloud.google.com/filestore/docs) | [Azure Files](https://learn.microsoft.com/en-us/azure/container-apps/storage-mounts) |
| Monitoring | CloudWatch + OpenTelemetry | Cloud Logging/Monitoring + OpenTelemetry | Azure Monitor/Application Insights |
| Durable jobs if required | SQS + worker on ECS | Cloud Tasks/Pub/Sub + worker | Service Bus + worker |

These are equivalent service categories, not a recommendation to deploy all options. Choose one provider and keep the API, database, secrets, and storage in the same region unless data-residency requirements say otherwise.

## Frontend hosting

Build with `npm ci`, `npm run typecheck`, and `npm run build`. Set `NEXT_PUBLIC_API_BASE_URL` at build/runtime according to the hosting mode; it is public configuration and must not contain credentials. Configure the API CORS allowlist for the production site origin. Add CDN caching only for static assets; meeting content and chat responses must not be shared-cacheable across users.

## Backend hosting

Run the existing Python 3.11 container on a managed container platform. Keep API instances stateless and scale them based on request concurrency/CPU, with per-provider timeouts and rate limits. Upload and chat calls currently perform embeddings and GPT synchronously; set gateway/request timeouts accordingly or introduce durable background jobs when real workload requires it.

## PostgreSQL

Use a managed PostgreSQL service with automated backups, point-in-time recovery, encryption at rest, restricted network access, connection limits, and tested restore procedures. Put `DATABASE_URL` in secrets management. Run migrations once per release and verify the migration revision before starting new code. Define transcript retention/deletion policies and validate cascade/vector cleanup behavior in staging.

## FAISS persistence

The current app writes an ID-mapped index file using atomic file replacement. A local container filesystem is ephemeral and is not suitable for production restarts. For a single API writer, mount durable POSIX storage such as EFS, Filestore, or Azure Files and back it up/version snapshots. Keep one writer or serialize updates; multiple independent local indexes will diverge.

Object storage (S3/Cloud Storage/Blob Storage) is useful for versioned index snapshots, but it is not a shared POSIX filesystem. If using it, download a snapshot to local disk, apply updates under a single-writer/lock scheme, then upload a versioned replacement. Define startup recovery and index/database consistency checks. If multi-writer scale or metadata filtering becomes important, evaluate a managed vector service as a deliberate architecture change.

## File storage

The current API streams uploads in memory up to the configured 10 MiB limit and stores original text in PostgreSQL; it does not retain the uploaded file as a separate object. At higher volume, store raw files in S3, Cloud Storage, or Blob Storage using generated object keys, server-side encryption, retention lifecycle rules, and database references. Keep size/type validation and malware/content checks at the upload boundary. Do not expose provider credentials to browsers.

## Secrets, identity, and access

Use workload identity/managed identity for service-to-service access and a secrets manager for the OpenAI key and any database credentials. Rotate credentials and audit secret access. Add OIDC-based authentication, tenant membership/roles, authorization on every `meeting_id`, and audit records before real customer use. Encrypt sensitive data in transit/at rest and define deletion propagation for database rows, objects, and vector IDs.

## Background work when needed

Do not add a queue preemptively. If upload/chat latency or provider throttling grows, split ingestion and analysis into idempotent jobs using SQS, Cloud Tasks/Pub/Sub, or Service Bus. Persist job/meeting status, retry only transient errors with backoff, make vector writes idempotent, and expose progress to the UI. Keep transcript upload durable before acknowledging the job. Avoid duplicate embeddings or action rows on retries.

## Monitoring and logging

Use structured logs with request/meeting IDs, route, stage, duration, status, provider error category, retrieved-hit count, and citation count. Never log API keys or full transcript/question bodies by default. Export metrics for upload size, parse warnings, embedding/GPT latency and errors, FAISS read/write errors, similarity-score distribution, no-context rate, and database health. Trace API → provider → database spans with sensitive attributes redacted. Alert on elevated provider failures, stale processing statuses, database saturation, and index/database ID mismatch. Add a tested backup/restore and incident runbook.

## Deployment gates

Before accepting real transcripts, complete live PostgreSQL migration/restore validation, OpenAI call and cost checks, authentication/authorization testing, persistent-index restart testing, citation-click browser checks, and privacy/retention review. These gates are not covered by the local mocked suite.
