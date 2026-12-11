"use client";

import Link from "next/link";
import { type FormEvent, useEffect, useRef, useState } from "react";
import { AlertCircle, ArrowUp, AudioLines, FileText, Globe2, LoaderCircle, Sparkles, WandSparkles } from "lucide-react";
import { askMeetings, listMeetings, type ApiChatCitation, type ApiMeeting } from "@/lib/api";

type ChatMessage = { role: "assistant" | "user"; text: string; citations?: ApiChatCitation[] };
const suggestions = ["What decisions have we made recently?", "Who owns the open follow-ups?", "What did the team discuss about onboarding?"];

export function AssistantChat() {
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [meetings, setMeetings] = useState<ApiMeeting[]>([]);
  const [meetingId, setMeetingId] = useState("");
  const [conversationId, setConversationId] = useState<string | null>(null);
  const scrollRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const controller = new AbortController();
    listMeetings(controller.signal).then(setMeetings).catch(() => {
      // The assistant can still work across all meetings if this optional scope list is unavailable.
    });
    return () => controller.abort();
  }, []);

  useEffect(() => {
    scrollRef.current?.scrollTo({ top: scrollRef.current.scrollHeight, behavior: "smooth" });
  }, [messages, loading, error]);

  async function sendQuestion(question: string, appendQuestion = true) {
    const clean = question.trim();
    if (!clean || loading) return;
    setError("");
    setInput("");
    if (appendQuestion) setMessages((previous) => [...previous, { role: "user", text: clean }]);
    setLoading(true);
    try {
      const response = await askMeetings(
        clean,
        meetingId ? Number(meetingId) : null,
        conversationId,
        (appendQuestion ? messages : messages.slice(0, -1)).map(({ role, text }) => ({ role, content: text })),
      );
      setConversationId(response.conversation_id);
      setMessages((previous) => [...previous, { role: "assistant", text: response.answer, citations: response.citations }]);
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Could not reach the MeetMind API. Check that the backend is running.");
    } finally {
      setLoading(false);
    }
  }

  function sendMessage(event?: FormEvent) {
    event?.preventDefault();
    void sendQuestion(input);
  }

  return <div className="assistant-page">
    <div className="assistant-top"><div className="assistant-breadcrumb"><span className="assistant-logo"><Sparkles size={16} /></span><span>AI assistant</span><label className="scope-select"><Globe2 size={14} /><select aria-label="Meeting scope" value={meetingId} onChange={(event) => setMeetingId(event.target.value)}><option value="">All meetings</option>{meetings.map((meeting) => <option key={meeting.id} value={meeting.id}>{meeting.title}</option>)}</select></label></div><div className="sample-label"><span /> Grounded in your transcripts</div></div>
    <div className="chat-scroll" ref={scrollRef}>
      {!messages.length && <div className="chat-intro"><div className="chat-mark"><WandSparkles size={22} /></div><h1>Ask your meetings anything.</h1><p>Find decisions, context and follow-ups across every conversation.</p><div className="suggestion-grid">{suggestions.map((suggestion) => <button className="suggestion-card" key={suggestion} onClick={() => void sendQuestion(suggestion)} disabled={loading}><span>{suggestion}</span><ArrowUp size={14} /></button>)}</div></div>}
      <div className="message-list">{messages.map((message, index) => message.role === "user" ? <div className="message-row user-row" key={`${index}-${message.text}`}><div className="user-message">{message.text}</div><span className="avatar avatar-violet avatar-small">JD</span></div> : <div className="assistant-message-row" key={`${index}-${message.text}`}><span className="assistant-avatar"><AudioLines size={15} /></span><div className="assistant-message"><div className="message-author">MeetMind <span>· Transcript answer</span></div><p>{message.text}</p>{Boolean(message.citations?.length) && <><div className="citation-label">SOURCES <span>·</span> {message.citations?.length}</div>{message.citations?.map((citation) => <Link className="citation-card" href={`/meetings/${citation.meeting_id}#line-${citation.timestamp}`} key={`${citation.source_id}-${citation.chunk_id}`}><span className="citation-file"><FileText size={15} /></span><span className="citation-copy"><strong>{citation.meeting_title}<em className="source-badge">{citation.source_id}</em></strong><span>{citation.speaker} <i>·</i> {citation.timestamp}</span><small>“{citation.excerpt}”</small></span><ArrowUp className="citation-open" size={14} /></Link>)}</>}</div></div>)}</div>
      {loading && <div className="assistant-message-row"><span className="assistant-avatar"><AudioLines size={15} /></span><div className="assistant-message"><div className="message-author">MeetMind <span>· Searching transcripts</span></div><div className="chat-loading"><LoaderCircle className="spin" size={16} /> Finding relevant sources and drafting an answer…</div></div></div>}
      {error && <div className="assistant-notice assistant-error"><AlertCircle size={16} /><span>{error}</span><button className="inline-action" onClick={() => { const last = [...messages].reverse().find((message) => message.role === "user"); if (last) void sendQuestion(last.text, false); }}>Retry</button></div>}
    </div>
    <div className="composer-area"><form className="chat-composer" onSubmit={sendMessage}><textarea aria-label="Ask about your meetings" placeholder={meetingId ? "Ask a question about this meeting…" : "Ask a question about your meetings…"} value={input} onChange={(event) => setInput(event.target.value)} onKeyDown={(event) => { if (event.key === "Enter" && !event.shiftKey) { event.preventDefault(); sendMessage(); } }} rows={2} disabled={loading} /><div className="composer-controls"><div><span className="composer-scope"><Globe2 size={12} />{meetingId ? meetings.find((item) => item.id === Number(meetingId))?.title ?? "Selected meeting" : "All uploaded meetings"}</span></div><button className="send-button" type="submit" disabled={!input.trim() || loading} aria-label="Send question">{loading ? <LoaderCircle className="spin" size={16} /> : <ArrowUp size={17} />}</button></div></form><p className="composer-footnote"><Sparkles size={12} /> Answers use retrieved transcript excerpts and include links to their sources.</p></div>
  </div>;
}
