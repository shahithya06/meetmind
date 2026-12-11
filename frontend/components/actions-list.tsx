"use client";

import Link from "next/link";
import { useMemo, useState } from "react";
import { ArrowRight, CalendarDays, Check, CheckCheck, Circle, Filter, ListTodo, Search } from "lucide-react";
import { actionItems, meetings, type TaskStatus } from "@/lib/mock-data";
import { PageHeading, StatusPill } from "@/components/app-shell";

const filters = ["All tasks", "Pending", "In Progress", "Completed"] as const;
function formatDue(date: string | null) { return date ? new Date(`${date}T12:00:00`).toLocaleDateString("en-US", { month: "short", day: "numeric" }) : "No due date"; }
function initials(name: string) { return name.split(" ").map((part) => part[0]).join("").slice(0, 2); }

export function ActionsList() {
  const [filter, setFilter] = useState<(typeof filters)[number]>("All tasks");
  const [query, setQuery] = useState("");
  const [statuses, setStatuses] = useState<Record<string, TaskStatus>>({});
  const items = useMemo(() => actionItems.filter((item) => {
    const current = statuses[item.id] ?? item.status;
    return (filter === "All tasks" || current === filter) && `${item.task} ${item.owner}`.toLowerCase().includes(query.toLowerCase());
  }), [filter, query, statuses]);
  function advance(id: string) {
    const current = statuses[id] ?? actionItems.find((item) => item.id === id)?.status ?? "Pending";
    const next: TaskStatus = current === "Pending" ? "In Progress" : current === "In Progress" ? "Completed" : "Pending";
    setStatuses((previous) => ({ ...previous, [id]: next }));
  }
  return <>
    <PageHeading eyebrow="Follow through" title="Action items" description="The next steps your team committed to in meetings." action={<span className="tasks-count"><ListTodo size={16} />{actionItems.length} tasks tracked</span>} />
    <section className="panel action-table-panel">
      <div className="action-toolbar"><div className="filter-tabs" role="tablist" aria-label="Filter action items">{filters.map((item) => <button key={item} role="tab" aria-selected={filter === item} className={filter === item ? "filter-tab active" : "filter-tab"} onClick={() => setFilter(item)}>{item}{item === "All tasks" && <span className="tab-count">{actionItems.length}</span>}</button>)}</div><label className="action-search"><Search size={15} /><input placeholder="Find a task..." aria-label="Search action items" value={query} onChange={(event) => setQuery(event.target.value)} /></label></div>
      <div className="table-scroll"><table className="data-table action-table"><thead><tr><th>TASK</th><th>OWNER</th><th>DUE DATE</th><th>SOURCE MEETING</th><th>STATUS</th><th /></tr></thead><tbody>{items.map((item) => { const status = statuses[item.id] ?? item.status; const meeting = meetings.find((candidate) => candidate.id === item.meetingId); return <tr key={item.id}><td><button className="task-name-button" onClick={() => advance(item.id)} title="Click to move task to the next status">{status === "Completed" ? <CheckCheck className="task-complete-icon" size={17} /> : <Circle className="task-open-icon" size={17} />}<span className={status === "Completed" ? "task-done" : ""}>{item.task}</span></button></td><td><div className="owner-cell"><span className="avatar avatar-owner">{item.initials}</span>{item.owner}</div></td><td><span className={item.due ? "due-cell" : "due-cell no-date"}><CalendarDays size={14} />{formatDue(item.due)}</span></td><td><Link href={`/meetings/${item.meetingId}`} className="source-meeting-link">{meeting?.title}<ArrowRight size={13} /></Link></td><td><button className="status-button" onClick={() => advance(item.id)} aria-label={`Change status for ${item.task}`}><StatusPill status={status} /></button></td><td><button className="row-more" aria-label={`Change task status for ${item.task}`} onClick={() => advance(item.id)}><Check size={15} /></button></td></tr>; })}</tbody></table>{items.length === 0 && <div className="empty-state"><div className="empty-state-icon"><Filter size={20} /></div><h3>No action items here</h3><p>Try another filter or search term.</p></div>}</div>
      <div className="table-footer"><span>Showing {items.length} of {actionItems.length} tasks</span><span>Click a task or status to cycle its status.</span></div>
    </section>
    <div className="honesty-note">Sample workspace data. Task status changes apply to this page preview only.</div>
  </>;
}
