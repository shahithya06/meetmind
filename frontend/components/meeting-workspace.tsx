"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { AlertCircle, ArrowLeft, ArrowRight, Bookmark, CalendarDays, CheckCircle2, CircleHelp, Clock3, FileText, ListChecks, LoaderCircle, MessageSquareText, Play, RefreshCw, Sparkles, Users } from "lucide-react";
import type { Meeting } from "@/lib/mock-data";
import { analyseMeeting, type ApiMeetingIntelligence } from "@/lib/api";
import { StatusPill } from "@/components/app-shell";

const tabs = ["Overview", "Transcript", "Decisions", "Action items"] as const;
type Tab = (typeof tabs)[number];
function formatDate(date: string) { return new Date(`${date}T12:00:00`).toLocaleDateString("en-US", { weekday: "long", month: "long", day: "numeric", year: "numeric" }); }
function initials(name: string) { return name.split(" ").map((part) => part[0]).join("").slice(0, 2); }
function timestampLabel(value: string | null) { return value ? <><Play size={11} fill="currentColor" /> Jump to {value}</> : "Source timestamp unavailable"; }

export function MeetingWorkspace({ meeting, initialIntelligence, onIntelligenceChange }: { meeting: Meeting; initialIntelligence: ApiMeetingIntelligence; onIntelligenceChange: (value: ApiMeetingIntelligence) => void }) {
  const [tab, setTab] = useState<Tab>("Overview");
  const [saved, setSaved] = useState(false);
  const [intelligence, setIntelligence] = useState(initialIntelligence);
  const [analysisLoading, setAnalysisLoading] = useState(false);
  const [analysisError, setAnalysisError] = useState("");
  const decisions = intelligence.key_decisions;
  const tasks = intelligence.action_items.map((item) => ({
    id: String(item.id), task: item.description, owner: item.assigned_to ?? "Unassigned",
    initials: item.assigned_to ? initials(item.assigned_to) : "—", due: item.due_date,
    status: item.status === "in_progress" ? "In Progress" as const : item.status === "completed" ? "Completed" as const : "Pending" as const,
  }));

  useEffect(() => {
    const target = window.location.hash.match(/^#line-(\d{2}:\d{2}:\d{2})$/)?.[1];
    if (!target) return;
    setTab("Transcript");
    window.setTimeout(() => document.getElementById(`line-${target}`)?.scrollIntoView({ behavior: "smooth", block: "center" }), 100);
  }, []);

  async function retryAnalysis() {
    setAnalysisLoading(true); setAnalysisError("");
    try {
      const updated = await analyseMeeting(meeting.id);
      setIntelligence(updated); onIntelligenceChange(updated);
    } catch (reason) {
      setAnalysisError(reason instanceof Error ? reason.message : "Could not analyse this meeting.");
    } finally { setAnalysisLoading(false); }
  }

  function jumpTo(timestamp: string | null) {
    if (!timestamp) return;
    setTab("Transcript");
    setTimeout(() => document.getElementById(`line-${timestamp}`)?.scrollIntoView({ behavior: "smooth", block: "center" }), 50);
  }

  return <>
    <div className="workspace-back"><Link href="/meetings"><ArrowLeft size={15} /> All meetings</Link><span>/</span><span>{meeting.category}</span></div>
    <div className="meeting-workspace-heading"><div><div className="meeting-title-line"><h1>{meeting.title}</h1><StatusPill status={meeting.status} /></div><div className="meeting-meta-line"><span><CalendarDays size={14} />{formatDate(meeting.date)}{meeting.time && ` at ${meeting.time}`}</span><span><Clock3 size={14} />{meeting.duration}</span><span><Users size={14} />{meeting.participants.length} participants</span></div></div><button className="button-secondary save-button" onClick={() => setSaved(!saved)}><Bookmark size={15} fill={saved ? "currentColor" : "none"} />{saved ? "Saved" : "Save"}</button></div>
    <div className="meeting-tabs" role="tablist" aria-label="Meeting sections">{tabs.map((item) => <button key={item} role="tab" aria-selected={tab === item} className={tab === item ? "meeting-tab active" : "meeting-tab"} onClick={() => setTab(item)}>{item}{item === "Decisions" && <span className="tab-count">{decisions.length}</span>}{item === "Action items" && <span className="tab-count">{tasks.length}</span>}</button>)}</div>
    {tab === "Overview" && <div className="workspace-columns">
      <aside className="workspace-left"><div className="workspace-nav-title">IN THIS MEETING</div><div className="meeting-nav-item active"><FileText size={15} />Meeting overview</div><div className="workspace-nav-title transcript-nav-label">TRANSCRIPT SECTIONS</div>{intelligence.discussion_topics.map((topic) => <div key={topic} className="topic-nav-item"><span>·</span><span>{topic}</span></div>)}</aside>
      <section className="workspace-center">
        <div className="content-card summary-card"><div className="card-title-row"><div className="section-icon violet"><Sparkles size={17} /></div><div><h2>Meeting summary</h2><p>{intelligence.analysis_status === "completed" ? "A recap grounded in this transcript" : `Analysis ${intelligence.analysis_status}`}</p></div></div>
          {intelligence.summary ? <p className="summary-text">{intelligence.summary}</p> : <p className="right-empty">No summary is available yet.</p>}
          {intelligence.analysis_status !== "completed" && <button className="button-secondary" disabled={analysisLoading} onClick={retryAnalysis}>{analysisLoading ? <LoaderCircle className="spin" size={14} /> : <RefreshCw size={14} />}{analysisLoading ? "Analysing…" : "Analyse transcript"}</button>}
          {intelligence.analysis_error && <p className="analysis-inline-error"><AlertCircle size={14} />{intelligence.analysis_error}</p>}{analysisError && <p className="analysis-inline-error"><AlertCircle size={14} />{analysisError}</p>}
          <div className="summary-footer"><span><Sparkles size={13} />{intelligence.analysis_status === "completed" ? "AI analysis" : "Transcript retained"}</span><button className="inline-action" onClick={() => setTab("Transcript")}>View transcript <ArrowRight size={14} /></button></div>
        </div>
        <div className="content-card"><div className="card-title-row"><div className="section-icon blue"><MessageSquareText size={17} /></div><div><h2>Key discussion points</h2><p>Topics identified from the transcript</p></div></div>{intelligence.discussion_topics.length ? <div className="discussion-list">{intelligence.discussion_topics.map((point) => <div className="discussion-item" key={point}><span className="discussion-bullet" />{point}</div>)}</div> : <p className="right-empty">No discussion topics available yet.</p>}</div>
        <div className="content-card"><div className="card-title-row"><div className="section-icon green"><CheckCircle2 size={17} /></div><div><h2>Key decisions</h2><p>{decisions.length} explicitly identified</p></div><button className="inline-action card-head-link" onClick={() => setTab("Decisions")}>See all <ArrowRight size={14} /></button></div>{decisions.length ? <div className="decision-list">{decisions.slice(0, 2).map((decision, index) => <div className="decision-item" key={`${decision.decision}-${index}`}><span className="decision-check"><CheckCircle2 size={15} /></span><div><strong>{decision.decision}</strong><button className="timestamp-link" onClick={() => jumpTo(decision.source_timestamp)}>{timestampLabel(decision.source_timestamp)}</button></div></div>)}</div> : <p className="right-empty">No explicit decisions identified.</p>}</div>
      </section>
      <aside className="workspace-right"><div className="right-section-heading"><span className="section-icon amber"><ListChecks size={16} /></span><div><h2>Action items</h2><p>{tasks.length} from this meeting</p></div><button className="icon-button small-icon-button" aria-label="View all action items" onClick={() => setTab("Action items")}><ArrowRight size={15} /></button></div>{tasks.length ? tasks.map((task) => <div className="workspace-task" key={task.id}><span className="task-check" /><div><strong>{task.task}</strong><div className="task-meta-row"><span className="avatar avatar-owner">{task.initials}</span><span>{task.owner}</span><span>·</span><span>{task.due ? new Date(`${task.due}T12:00:00`).toLocaleDateString("en-US", { month: "short", day: "numeric" }) : "No deadline"}</span></div></div></div>) : <p className="right-empty">No action items identified.</p>}<div className="right-divider" /><div className="right-section-heading"><span className="section-icon blue"><Users size={16} /></span><div><h2>Participants</h2><p>{meeting.participants.length} people</p></div></div>{meeting.participants.map((person, index) => <div className="participant-row" key={person}><span className={`avatar participant-avatar participant-${index % 4}`}>{initials(person)}</span><span>{person}</span><span className="participant-role" /></div>)}<div className="workspace-disclaimer"><Sparkles size={13} />Intelligence extracted from transcript</div></aside>
    </div>}
    {tab === "Transcript" && <div className="transcript-layout"><aside className="transcript-outline"><div className="workspace-nav-title">TRANSCRIPT SECTIONS</div>{meeting.transcript.map((line) => <button key={line.time} className="topic-nav-item" onClick={() => document.getElementById(`line-${line.time}`)?.scrollIntoView({ behavior: "smooth", block: "center" })}><span>{line.time.slice(0, 5)}</span><span>{line.speaker}</span></button>)}</aside><section className="transcript-paper"><div className="transcript-heading"><div><h2>Full transcript</h2><p>{meeting.transcript.length} sections · {meeting.duration}</p></div><button className="button-secondary" onClick={() => navigator.clipboard?.writeText(meeting.transcript.map((line) => `[${line.time}] ${line.speaker}: ${line.text}`).join("\n"))}><FileText size={14} /> Copy transcript</button></div>{meeting.transcript.map((line) => <article id={`line-${line.time}`} className="transcript-line" key={line.time}><button className="transcript-time" onClick={() => navigator.clipboard?.writeText(line.time)}>{line.time}</button><div><div className="speaker-name">{line.speaker}</div><p>{line.text}</p></div></article>)}</section></div>}
    {tab === "Decisions" && <section className="panel tab-content-panel"><div className="tab-content-heading"><span className="section-icon green"><CheckCircle2 size={17} /></span><div><h2>Decisions</h2><p>Explicit agreements identified in the transcript</p></div></div>{decisions.length ? decisions.map((decision, index) => <article className="decision-full" key={`${decision.decision}-${index}`}><div className="decision-check"><CheckCircle2 size={16} /></div><div><strong>{decision.decision}</strong><button className="timestamp-link" onClick={() => jumpTo(decision.source_timestamp)}>{timestampLabel(decision.source_timestamp)}</button></div></article>) : <p className="right-empty">No explicit decisions identified.</p>}</section>}
    {tab === "Action items" && <section className="panel tab-content-panel"><div className="tab-content-heading"><span className="section-icon amber"><ListChecks size={17} /></span><div><h2>Action items</h2><p>Tasks and only explicitly mentioned owners or deadlines</p></div></div>{tasks.length ? tasks.map((task) => <article className="workspace-task task-full" key={task.id}><span className="task-check" /><div className="task-full-main"><strong>{task.task}</strong><div className="task-meta-row"><span className="avatar avatar-owner">{task.initials}</span><span>{task.owner}</span><span>·</span><span>{task.due ? `Due ${new Date(`${task.due}T12:00:00`).toLocaleDateString("en-US", { month: "short", day: "numeric", year: "numeric" })}` : "No deadline mentioned"}</span></div></div><StatusPill status={task.status} /></article>) : <p className="right-empty">No action items identified.</p>}</section>}
    <div className="workspace-bottom-note"><CircleHelp size={14} /> Insights are generated from the transcript. Always verify important decisions.</div>
  </>;
}
