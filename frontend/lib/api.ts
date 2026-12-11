export type ApiMeeting = {
  id: number;
  title: string;
  original_filename: string;
  meeting_date: string;
  duration: number | null;
  participants: string[];
  status: "processing" | "processed" | "failed";
  analysis_status: "pending" | "processing" | "completed" | "failed";
  created_at: string;
};

export type ApiIntelligenceActionItem = {
  id: number;
  description: string;
  assigned_to: string | null;
  due_date: string | null;
  status: "pending" | "in_progress" | "completed";
  source_timestamp: string | null;
};

export type ApiMeetingIntelligence = {
  meeting_id: number;
  analysis_status: "pending" | "processing" | "completed" | "failed";
  analysis_error: string | null;
  summary: string | null;
  discussion_topics: string[];
  key_decisions: { decision: string; source_timestamp: string | null }[];
  action_items: ApiIntelligenceActionItem[];
};

export type ApiChatCitation = {
  source_id: string;
  chunk_id: number;
  meeting_id: number;
  meeting_title: string;
  speaker: string;
  timestamp: string;
  excerpt: string;
};

export type ApiChatResponse = {
  answer: string;
  citations: ApiChatCitation[];
  conversation_id: string;
};

export type ApiTranscriptSegment = {
  id: number;
  speaker: string;
  timestamp: string;
  content: string;
  segment_index: number;
};

export type ApiTranscript = {
  meeting_id: number;
  original_filename: string;
  source_text: string;
  segments: ApiTranscriptSegment[];
};

export type ApiMeetingUpload = ApiMeeting & {
  segments_created: number;
  chunks_created: number;
  warnings: string[];
};

export class ApiError extends Error {
  status: number;
  meetingId?: number;

  constructor(message: string, status: number, meetingId?: number) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.meetingId = meetingId;
  }
}

export function apiUrl(path: string) {
  const base = (process.env.NEXT_PUBLIC_API_BASE_URL || "http://localhost:8000/api/v1").replace(/\/$/, "");
  return `${base}${path.startsWith("/") ? path : `/${path}`}`;
}

async function parseError(response: Response): Promise<ApiError> {
  let detail: unknown;
  try { detail = (await response.json()).detail; } catch { detail = undefined; }
  if (typeof detail === "string") return new ApiError(detail, response.status);
  if (detail && typeof detail === "object") {
    const record = detail as { message?: unknown; existing_meeting_id?: unknown; meeting_id?: unknown };
    const meetingId = typeof record.meeting_id === "number" ? record.meeting_id : typeof record.existing_meeting_id === "number" ? record.existing_meeting_id : undefined;
    return new ApiError(typeof record.message === "string" ? record.message : `Request failed (${response.status})`, response.status, meetingId);
  }
  return new ApiError(`Request failed (${response.status})`, response.status);
}

export async function listMeetings(signal?: AbortSignal): Promise<ApiMeeting[]> {
  const response = await fetch(apiUrl("/meetings"), { signal, cache: "no-store" });
  if (!response.ok) throw await parseError(response);
  return response.json();
}

export async function getMeeting(id: string, signal?: AbortSignal): Promise<ApiMeeting> {
  const response = await fetch(apiUrl(`/meetings/${encodeURIComponent(id)}`), { signal, cache: "no-store" });
  if (!response.ok) throw await parseError(response);
  return response.json();
}

export async function getTranscript(id: string, signal?: AbortSignal): Promise<ApiTranscript> {
  const response = await fetch(apiUrl(`/meetings/${encodeURIComponent(id)}/transcript`), { signal, cache: "no-store" });
  if (!response.ok) throw await parseError(response);
  return response.json();
}

export async function getMeetingIntelligence(id: string, signal?: AbortSignal): Promise<ApiMeetingIntelligence> {
  const response = await fetch(apiUrl(`/meetings/${encodeURIComponent(id)}/intelligence`), { signal, cache: "no-store" });
  if (!response.ok) throw await parseError(response);
  return response.json();
}

export async function analyseMeeting(id: string): Promise<ApiMeetingIntelligence> {
  const response = await fetch(apiUrl(`/meetings/${encodeURIComponent(id)}/analyse`), { method: "POST", cache: "no-store" });
  if (!response.ok) throw await parseError(response);
  return response.json();
}

export async function askMeetings(question: string, meetingId: number | null, conversationId: string | null, history: { role: "user" | "assistant"; content: string }[]): Promise<ApiChatResponse> {
  const response = await fetch(apiUrl("/chat"), {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ question, meeting_id: meetingId, conversation_id: conversationId, history }),
  });
  if (!response.ok) throw await parseError(response);
  return response.json();
}

export function uploadTranscript(file: File, onProgress: (progress: number) => void, title?: string): Promise<ApiMeetingUpload> {
  return new Promise((resolve, reject) => {
    const request = new XMLHttpRequest();
    request.open("POST", apiUrl("/meetings/upload"));
    request.responseType = "json";
    request.upload.onprogress = (event) => {
      if (event.lengthComputable) onProgress(Math.round((event.loaded / event.total) * 100));
    };
    request.onerror = () => reject(new ApiError("Could not reach the MeetMind API. Check that the backend is running.", 0));
    request.onabort = () => reject(new ApiError("Upload was cancelled.", 0));
    request.onload = () => {
      const body = request.response;
      if (request.status < 200 || request.status >= 300) {
        const detail = body?.detail;
        if (typeof detail === "string") reject(new ApiError(detail, request.status));
        else if (detail && typeof detail === "object") {
          const info = detail as { message?: unknown; meeting_id?: unknown; existing_meeting_id?: unknown };
          const meetingId = typeof info.meeting_id === "number" ? info.meeting_id : typeof info.existing_meeting_id === "number" ? info.existing_meeting_id : undefined;
          reject(new ApiError(typeof info.message === "string" ? info.message : `Upload failed (${request.status})`, request.status, meetingId));
        } else reject(new ApiError(`Upload failed (${request.status})`, request.status));
        return;
      }
      resolve(body as ApiMeetingUpload);
    };
    const form = new FormData();
    form.append("file", file, file.name);
    if (title?.trim()) form.append("title", title.trim());
    request.send(form);
  });
}
