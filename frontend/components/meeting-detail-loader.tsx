"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { AlertCircle, ArrowLeft, LoaderCircle } from "lucide-react";
import { MeetingWorkspace } from "@/components/meeting-workspace";
import { getMeeting, getMeetingIntelligence, getTranscript, type ApiMeeting, type ApiMeetingIntelligence, type ApiTranscript } from "@/lib/api";
import type { Meeting } from "@/lib/mock-data";

function durationLabel(seconds: number | null) {
  if (seconds === null) return "Not available";
  const minutes = Math.floor(seconds / 60);
  return minutes ? `${minutes} min` : `${seconds} sec`;
}

function toWorkspaceMeeting(record: ApiMeeting, transcript: ApiTranscript): Meeting {
  const createdAt = new Date(record.created_at);
  const status = record.status === "processed" ? "Processed" : record.status === "failed" ? "Failed" : "Processing";
  return {
    id: String(record.id),
    title: record.title,
    date: record.meeting_date,
    time: Number.isNaN(createdAt.getTime()) ? "" : createdAt.toLocaleTimeString("en-US", { hour: "numeric", minute: "2-digit" }),
    duration: durationLabel(record.duration),
    participants: record.participants,
    category: "Uploaded transcript",
    summary: "",
    discussion: [],
    decisions: [],
    transcript: transcript.segments.map((segment) => ({ time: segment.timestamp, speaker: segment.speaker, text: segment.content })),
    status,
  };
}

export function MeetingDetailLoader({ id }: { id: string }) {
  const [meeting, setMeeting] = useState<Meeting | null>(null);
  const [intelligence, setIntelligence] = useState<ApiMeetingIntelligence | null>(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);
  const [retry, setRetry] = useState(0);

  useEffect(() => {
    const controller = new AbortController();
    setLoading(true); setError("");
    Promise.all([getMeeting(id, controller.signal), getTranscript(id, controller.signal), getMeetingIntelligence(id, controller.signal)]).then(([record, transcript, analysis]) => {
      setMeeting(toWorkspaceMeeting(record, transcript));
      setIntelligence(analysis);
    }).catch((reason: unknown) => {
      if (controller.signal.aborted) return;
      setMeeting(null);
      setError(reason instanceof Error ? reason.message : "Could not load this meeting.");
    }).finally(() => { if (!controller.signal.aborted) setLoading(false); });
    return () => controller.abort();
  }, [id, retry]);

  if (loading) return <div className="meeting-load-state"><LoaderCircle className="spin" size={22} /><span>Loading meeting transcript…</span></div>;
  if (meeting && intelligence) return <MeetingWorkspace meeting={meeting} initialIntelligence={intelligence} onIntelligenceChange={setIntelligence} />;
  return <section className="panel meeting-load-error"><span className="empty-state-icon error-icon"><AlertCircle size={20} /></span><h2>Couldn’t load this meeting</h2><p>{error}</p><div><button className="button-secondary" onClick={() => setRetry((value) => value + 1)}>Try again</button><Link className="text-link" href="/meetings"><ArrowLeft size={14} /> Back to meetings</Link></div></section>;
}
