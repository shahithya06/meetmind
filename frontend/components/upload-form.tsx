"use client";

import Link from "next/link";
import { type ChangeEvent, type DragEvent, useRef, useState } from "react";
import { AlertCircle, ArrowLeft, CheckCircle2, FileText, FileUp, LoaderCircle, RotateCcw, ShieldCheck, Sparkles, UploadCloud, X } from "lucide-react";
import { ApiError, ApiMeetingUpload, uploadTranscript } from "@/lib/api";

type UploadState = "idle" | "reading" | "ready" | "uploading" | "processing" | "success" | "error";
const MAX_BYTES = 10 * 1024 * 1024;

export function UploadForm() {
  const inputRef = useRef<HTMLInputElement>(null);
  const [state, setState] = useState<UploadState>("idle");
  const [file, setFile] = useState<File | null>(null);
  const [text, setText] = useState("");
  const [progress, setProgress] = useState(0);
  const [error, setError] = useState("");
  const [errorMeetingId, setErrorMeetingId] = useState<number | undefined>();
  const [meeting, setMeeting] = useState<ApiMeetingUpload | null>(null);
  const [dragging, setDragging] = useState(false);

  function selectFile(selected?: File) {
    if (!selected) return;
    setError(""); setErrorMeetingId(undefined); setText(""); setProgress(0); setMeeting(null);
    if (!selected.name.toLowerCase().endsWith(".txt")) { setFile(null); setState("error"); setError("Please choose a plain text (.txt) file."); return; }
    if (selected.size > MAX_BYTES) { setFile(null); setState("error"); setError("This file is larger than 10 MB. Choose a smaller transcript."); return; }
    if (!selected.size) { setFile(null); setState("error"); setError("This file is empty. Choose a transcript with content."); return; }
    setFile(selected); setState("reading");
    const reader = new FileReader();
    reader.onerror = () => { setState("error"); setError("We couldn’t read this file. Try selecting it again."); };
    reader.onload = () => {
      const contents = typeof reader.result === "string" ? reader.result : "";
      if (!contents.trim()) { setState("error"); setError("This file doesn’t contain readable text."); return; }
      setText(contents); setState("ready");
    };
    reader.readAsText(selected);
  }

  function onChange(event: ChangeEvent<HTMLInputElement>) { selectFile(event.target.files?.[0]); event.target.value = ""; }
  function onDrop(event: DragEvent<HTMLDivElement>) { event.preventDefault(); setDragging(false); selectFile(event.dataTransfer.files[0]); }
  function reset() { setFile(null); setText(""); setProgress(0); setError(""); setErrorMeetingId(undefined); setMeeting(null); setState("idle"); }

  async function submitUpload() {
    if (!file || state !== "ready") return;
    setError(""); setErrorMeetingId(undefined); setProgress(0); setState("uploading");
    try {
      const result = await uploadTranscript(file, (value) => {
        setProgress(value);
        if (value >= 100) setState("processing");
      });
      setMeeting(result); setState("success");
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Transcript upload failed.");
      if (reason instanceof ApiError) setErrorMeetingId(reason.meetingId);
      setState("error");
    }
  }

  const lineCount = text.split(/\r?\n/).filter((line) => line.trim()).length;
  const busy = state === "uploading" || state === "processing";
  return <>
    <div className="upload-back"><Link href="/meetings"><ArrowLeft size={15} /> Back to meetings</Link></div>
    <div className="upload-heading"><span className="upload-heading-icon"><FileUp size={20} /></span><div><div className="eyebrow">Add to your workspace</div><h1>Upload a transcript</h1><p>Turn a meeting transcript into clear, useful takeaways.</p></div></div>
    <div className="upload-layout"><div className="upload-main-column">
      {state === "success" && meeting ? <section className="upload-success-card"><div className="success-mark"><CheckCircle2 size={23} /></div><div><div className="eyebrow">Upload complete</div><h2>{meeting.title}</h2><p>{meeting.status !== "processed" ? `Processing status: ${meeting.status}.` : meeting.analysis_status === "completed" ? "Transcript stored, indexed, and analysed." : meeting.analysis_status === "failed" ? "Transcript stored and indexed. Analysis failed; open the meeting to retry." : "Transcript stored and indexed. Analysis is pending."}</p><div className="upload-result-stats"><span>{meeting.segments_created} transcript segments</span><span>{meeting.chunks_created} searchable chunks</span></div>{meeting.warnings.length > 0 && <details className="upload-warnings"><summary>{meeting.warnings.length} transcript formatting note{meeting.warnings.length === 1 ? "" : "s"}</summary><ul>{meeting.warnings.map((warning) => <li key={warning}>{warning}</li>)}</ul></details>}<div className="success-actions"><Link className="button-primary" href={`/meetings/${meeting.id}`}>Open meeting</Link><button className="button-secondary" onClick={reset}>Upload another</button><Link className="text-link" href="/meetings">View meetings</Link></div></div></section> : <>
        <section className={`dropzone ${dragging ? "dragging" : ""} ${state === "error" ? "drop-error" : ""}`} onDragOver={(event) => { event.preventDefault(); setDragging(true); }} onDragLeave={() => setDragging(false)} onDrop={onDrop}>
          {state === "idle" || state === "error" ? <><div className="drop-icon"><UploadCloud size={24} /></div><h2>Drop your transcript here</h2><p>or <button className="browse-link" onClick={() => inputRef.current?.click()}>browse files</button> from your computer</p><div className="file-rules"><span><FileText size={14} /> TXT files only</span><span>Up to 10 MB</span></div>{state === "error" && <div className="upload-error"><AlertCircle size={15} />{error}</div>}{state === "error" && errorMeetingId && <Link className="existing-meeting-link" href={`/meetings/${errorMeetingId}`}>Open the saved meeting #{errorMeetingId}</Link>}</> : <div className="selected-file"><div className="selected-file-icon">{busy ? <LoaderCircle className="spin" size={22} /> : <CheckCircle2 size={22} />}</div><div className="selected-file-info"><strong>{file?.name}</strong><span>{state === "reading" ? "Reading transcript locally…" : state === "ready" ? `${(file!.size / 1024).toFixed(0)} KB · ${lineCount} lines · Ready to upload` : state === "uploading" ? `Uploading… ${progress}%` : "Transcript received · generating embeddings and indexing…"}</span>{busy && <div className="progress-track"><span style={{ width: `${state === "processing" ? 100 : Math.max(progress, 3)}%` }} /></div>}</div>{state === "ready" && <button className="remove-file" onClick={reset} aria-label="Remove selected file"><X size={17} /></button>}</div>}
          <input ref={inputRef} type="file" accept=".txt,text/plain" hidden onChange={onChange} aria-label="Choose transcript text file" />
        </section>
        {state === "ready" && <section className="preview-card"><div className="preview-header"><div><span className="preview-status"><CheckCircle2 size={14} /> File validated</span><h2>Transcript preview</h2><p>The file is sent to your configured MeetMind API when you upload.</p></div><button className="button-secondary" onClick={reset}><RotateCcw size={14} /> Choose another</button></div><pre className="transcript-preview">{text.slice(0, 1400)}{text.length > 1400 ? "\n…" : ""}</pre></section>}
        <div className="upload-action-row"><button className="button-primary" disabled={state !== "ready"} onClick={submitUpload}>{busy ? <LoaderCircle className="spin" size={16} /> : <Sparkles size={16} />}{state === "processing" ? "Processing transcript…" : state === "uploading" ? "Uploading transcript…" : "Upload and process"}</button><span>Transcript text is sent to your API; OpenAI processes chunks for embeddings and analysis.</span></div>
      </>}
    </div>
    <aside className="upload-aside"><div className="upload-aside-heading"><Sparkles size={16} /><span>What happens next?</span></div><div className="upload-step"><span className="step-number">1</span><div><strong>We read your transcript</strong><p>Speaker labels and timestamps are stored with each segment.</p></div></div><div className="upload-step"><span className="step-number muted-step">2</span><div><strong>MeetMind prepares search</strong><p>Transcript chunks are embedded and added to the local vector index.</p></div></div><div className="upload-step"><span className="step-number muted-step">3</span><div><strong>Your meeting, made useful</strong><p>GPT extracts a summary, decisions and action items for the workspace.</p></div></div><div className="privacy-note"><ShieldCheck size={16} /><span>Uploads go to the configured API. OpenAI receives transcript text for embeddings and meeting analysis.</span></div></aside>
    </div>
  </>;
}
