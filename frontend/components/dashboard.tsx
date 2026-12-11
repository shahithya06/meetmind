"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { ArrowDownRight, ArrowRight, ArrowUpRight, CalendarDays, Check, Plus, Sparkles } from "lucide-react";
import { actionItems, meetings } from "@/lib/mock-data";
import { PageHeading, PrimaryButton } from "@/components/app-shell";

function dateLabel(date: string) {
  return new Date(`${date}T12:00:00`).toLocaleDateString("en-US", { month: "short", day: "numeric" });
}

export function Dashboard() {
  const [today, setToday] = useState("");
  const pending = actionItems.filter((item) => item.status !== "Completed");
  const decisionCount = meetings.reduce((count, meeting) => count + meeting.decisions.length, 0);

  useEffect(() => {
    setToday(new Intl.DateTimeFormat("en-US", { weekday: "long", month: "long", day: "numeric" }).format(new Date()));
  }, []);

  return <>
    <PageHeading eyebrow={today || "Today"} title="Good morning, Jordan" description="Here’s what’s happening across your meetings." action={<PrimaryButton href="/upload" icon={<Plus size={17} />}>Upload transcript</PrimaryButton>} />
    <div className="metric-grid">
      <article className="metric-card"><div className="metric-top"><span className="metric-label">Meetings analysed</span><span className="metric-icon indigo"><CalendarDays size={17} /></span></div><div className="metric-number">{meetings.length}<span className="metric-trend positive"><ArrowUpRight size={14} /> 18%</span></div><div className="metric-foot">vs. last month</div></article>
      <article className="metric-card"><div className="metric-top"><span className="metric-label">Decisions captured</span><span className="metric-icon violet"><Sparkles size={17} /></span></div><div className="metric-number">{decisionCount}<span className="metric-trend positive"><ArrowUpRight size={14} /> 12%</span></div><div className="metric-foot">across all meetings</div></article>
      <article className="metric-card"><div className="metric-top"><span className="metric-label">Open action items</span><span className="metric-icon amber"><Check size={17} /></span></div><div className="metric-number">{pending.length}<span className="metric-trend neutral"><ArrowDownRight size={14} /> 2</span></div><div className="metric-foot">2 due this week</div></article>
    </div>
    <div className="dashboard-grid dashboard-grid-single">
      <section className="panel action-preview">
        <div className="panel-heading"><div><h2>Action items</h2><p>Keep your next steps moving</p></div><Link className="text-link" href="/actions">View all <ArrowRight size={14} /></Link></div>
        <div className="action-preview-list">{pending.slice(0, 4).map((item, index) => <div className="preview-action" key={item.id}><span className={`task-check check-${index}`} aria-hidden="true" /><div className="preview-action-copy"><strong>{item.task}</strong><span>{item.owner} <i>·</i> {item.due ? `Due ${dateLabel(item.due)}` : "No due date"}</span></div></div>)}</div>
      </section>
    </div>
  </>;
}
