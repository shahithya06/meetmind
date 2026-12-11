"use client";

import Link from "next/link";
import { useEffect, useMemo, useState } from "react";
import { AlertCircle, ArrowRight, CalendarDays, Clock3, FileText, LoaderCircle, Search, SlidersHorizontal, Users } from "lucide-react";
import { ApiMeeting, listMeetings } from "@/lib/api";
import { PageHeading, PrimaryButton, StatusPill } from "@/components/app-shell";

function formatDate(date: string) { return new Date(`${date}T12:00:00`).toLocaleDateString("en-US", { month: "short", day: "numeric", year: "numeric" }); }
function formatDuration(seconds: number | null) { if (seconds === null) return "Duration unavailable"; const minutes = Math.floor(seconds / 60); return minutes ? `${minutes} min` : `${seconds} sec`; }
function displayStatus(status: ApiMeeting["status"]) { return status === "processed" ? "Analysed" : status === "failed" ? "Failed" : "Processing"; }

export function MeetingsList() {
  const [meetings, setMeetings] = useState<ApiMeeting[]>([]);
  const [query, setQuery] = useState("");
  const [period, setPeriod] = useState("all");
  const [status, setStatus] = useState("all");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [refreshKey, setRefreshKey] = useState(0);

  useEffect(() => {
    const controller = new AbortController();
    setLoading(true); setError("");
    listMeetings(controller.signal).then(setMeetings).catch((reason: unknown) => {
      if (!controller.signal.aborted) setError(reason instanceof Error ? reason.message : "Could not load meetings.");
    }).finally(() => { if (!controller.signal.aborted) setLoading(false); });
    return () => controller.abort();
  }, [refreshKey]);

  const visibleMeetings = useMemo(() => meetings.filter((meeting) => {
    const searchable = `${meeting.title} ${meeting.original_filename} ${meeting.participants.join(" ")}`.toLowerCase();
    const matchesQuery = searchable.includes(query.toLowerCase());
    const matchesStatus = status === "all" || meeting.status === status;
    const date = new Date(`${meeting.meeting_date}T12:00:00`);
    const now = new Date();
    const days = period === "week" ? 7 : 30;
    const matchesPeriod = period === "all" || (date >= new Date(now.getFullYear(), now.getMonth(), now.getDate() - days) && date <= now);
    return matchesQuery && matchesStatus && matchesPeriod;
  }), [meetings, period, query, status]);

  return <>
    <PageHeading eyebrow="Your library" title="Meetings" description="Every conversation, organised and ready to revisit." action={<PrimaryButton href="/upload"><FileText size={16} /> Upload transcript</PrimaryButton>} />
    <section className="panel meetings-panel">
      <div className="list-toolbar"><div className="search-field"><Search size={16} /><input aria-label="Search meetings" placeholder="Search meetings, people..." value={query} onChange={(event) => setQuery(event.target.value)} />{query && <button onClick={() => setQuery("")} aria-label="Clear search">×</button>}</div><div className="filter-group"><SlidersHorizontal size={16} /><label className="visually-hidden" htmlFor="meeting-period">Date</label><select id="meeting-period" value={period} onChange={(event) => setPeriod(event.target.value)}><option value="all">Any date</option><option value="week">Last 7 days</option><option value="month">Last 30 days</option></select><label className="visually-hidden" htmlFor="meeting-status">Status</label><select id="meeting-status" value={status} onChange={(event) => setStatus(event.target.value)}><option value="all">All statuses</option><option value="processed">Analysed</option><option value="processing">Processing</option><option value="failed">Failed</option></select></div></div>
      <div className="meeting-list-meta"><span>{visibleMeetings.length} {visibleMeetings.length === 1 ? "meeting" : "meetings"}</span><span>Sorted by most recent</span></div>
      {loading ? <div className="empty-state"><LoaderCircle className="spin" size={21} /><p>Loading your meetings…</p></div> : error ? <div className="empty-state"><div className="empty-state-icon error-icon"><AlertCircle size={20} /></div><h3>Couldn’t load meetings</h3><p>{error}</p><button className="button-secondary" onClick={() => setRefreshKey((value) => value + 1)}>Try again</button></div> : <div className="meeting-list">{visibleMeetings.map((meeting, index) => <Link href={`/meetings/${meeting.id}`} className="meeting-row" key={meeting.id}>
        <span className={`meeting-file-icon file-${index % 5}`}><FileText size={17} /></span><div className="meeting-row-main"><div className="meeting-row-title"><strong>{meeting.title}</strong><StatusPill status={displayStatus(meeting.status)} /></div><div className="meeting-row-meta"><span><CalendarDays size={13} />{formatDate(meeting.meeting_date)}</span><span><Clock3 size={13} />{formatDuration(meeting.duration)}</span><span><Users size={13} />{meeting.participants.length ? meeting.participants.join(", ") : "No speakers detected"}</span></div></div><span className="meeting-insight-count">{meeting.original_filename}</span><ArrowRight className="meeting-row-arrow" size={17} />
      </Link>)}{visibleMeetings.length === 0 && <div className="empty-state"><div className="empty-state-icon"><Search size={20} /></div><h3>{meetings.length ? "No meetings found" : "No meetings uploaded yet"}</h3><p>{meetings.length ? "Try another search or adjust your filters." : "Upload a TXT transcript to add the first meeting to your library."}</p>{meetings.length ? <button className="button-secondary" onClick={() => { setQuery(""); setPeriod("all"); setStatus("all"); }}>Clear filters</button> : <PrimaryButton href="/upload"><FileText size={14} /> Upload transcript</PrimaryButton>}</div>}</div>}
    </section>
  </>;
}
