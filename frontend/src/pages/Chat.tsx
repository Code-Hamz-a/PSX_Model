import { Check, Copy, Mic, Paperclip, SendHorizontal, ThumbsDown, ThumbsUp, Trash2, User } from "lucide-react";
import { Fragment, type ReactNode, useEffect, useRef, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { useChat } from "../api/hooks";
import type { ChatResponse, ChatTable } from "../api/types";
import icon from "../assets/brand/stocknova-icon.svg";
import { Change } from "../components/ui";
import { date, labelClass, price, signed } from "../lib/format";
import { useStoredState } from "../lib/storage";

interface Message {
  id: string;
  role: "user" | "bot";
  text: string;
  at: string;
  data?: ChatResponse;
  feedback?: "up" | "down";
  error?: boolean;
}

const HISTORY_KEY = "stocknova.chat";
const MAX_HISTORY = 40;
const SUGGESTIONS = [
  "Top stocks to buy this week",
  "Aaj market kaisi rahi?",
  "OGDC ke bare mein batao",
  "Is mahine ke best sectors",
  "Kin shares se bachna chahiye?",
  "Compare LUCK DGKC MLCF",
];

const newId = () => `${Date.now()}-${Math.random().toString(36).slice(2, 8)}`;
const clock = (iso: string) => new Date(iso).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });

export function Chat() {
  const [messages, setMessages] = useStoredState<Message[]>(HISTORY_KEY, []);
  const [draft, setDraft] = useState("");
  const chat = useChat();
  const listRef = useRef<HTMLDivElement>(null);
  // /chat?q=... asks a question straight away (e.g. "Ask AI" links from other pages).
  const [params, setParams] = useSearchParams();
  const asked = useRef(false);

  useEffect(() => {
    listRef.current?.scrollTo({ top: listRef.current.scrollHeight, behavior: "smooth" });
  }, [messages.length, chat.isPending]);

  const send = (text: string) => {
    const message = text.trim();
    if (!message || chat.isPending) return;
    setDraft("");
    const add = (m: Message) => setMessages((all) => [...all, m].slice(-MAX_HISTORY));
    add({ id: newId(), role: "user", text: message, at: new Date().toISOString() });
    chat.mutate(message, {
      onSuccess: (data) => add({ id: newId(), role: "bot", text: data.reply, at: new Date().toISOString(), data }),
      onError: (e) => {
        console.error("StockNova chat request failed:", e);
        add({
          id: newId(), role: "bot", at: new Date().toISOString(), error: true,
          text: "Sorry, I couldn't get an answer right now. Please try again in a moment.",
        });
      },
    });
  };

  useEffect(() => {
    const q = params.get("q");
    if (q && !asked.current) {
      asked.current = true;
      setParams({}, { replace: true });
      send(q);
    }
  }); // eslint-disable-line react-hooks/exhaustive-deps

  const rate = (id: string, feedback: "up" | "down") =>
    setMessages((all) => all.map((m) => (m.id === id ? { ...m, feedback: m.feedback === feedback ? undefined : feedback } : m)));

  const lastBot = [...messages].reverse().find((m) => m.role === "bot");

  return (
    <div className="chat-page">
      <div className="page-head">
        <div>
          <h1 className="page-title">AI Chatbot</h1>
          <div className="page-sub">Your intelligent assistant for PSX market insights</div>
        </div>
        {messages.length > 0 && (
          <button className="btn-ghost" onClick={() => setMessages([])}><Trash2 size={15} /> New chat</button>
        )}
      </div>

      <section className="card chat-card">
        <div className="chat-list" ref={listRef}>
          {messages.length === 0 && <Welcome onPick={send} />}
          {messages.map((m) =>
            m.role === "user" ? (
              <div key={m.id} className="msg user">
                <div className="bubble">{m.text}</div>
                <div className="avatar user-avatar"><User size={16} /></div>
              </div>
            ) : (
              <BotMessage key={m.id} m={m} onRate={rate} followups={m.id === lastBot?.id && !chat.isPending ? m.data?.followups : undefined} onPick={send} />
            ),
          )}
          {chat.isPending && (
            <div className="msg bot">
              <img className="avatar" src={icon} alt="" />
              <div className="bubble typing"><span /><span /><span /> Analyzing market data...</div>
            </div>
          )}
        </div>

        <form className="chat-input" onSubmit={(e) => { e.preventDefault(); send(draft); }}>
          <button type="button" className="icon-plain" disabled title="Attachments are not available yet"><Paperclip size={18} /></button>
          <textarea
            rows={1}
            value={draft}
            placeholder="Ask about stocks, sectors or the market... (English or Roman Urdu)"
            onChange={(e) => setDraft(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); send(draft); }
            }}
          />
          <button type="button" className="icon-plain" disabled title="Voice input is not available yet"><Mic size={18} /></button>
          <button type="submit" className="send-btn" disabled={!draft.trim() || chat.isPending} aria-label="Send"><SendHorizontal size={18} /></button>
        </form>
      </section>
      <div className="small muted chat-foot">
        Answers come from StockNova's own PSX data and AI model. They are not investment advice.
      </div>
    </div>
  );
}

function Welcome({ onPick }: { onPick: (q: string) => void }) {
  return (
    <div className="chat-welcome">
      <img src={icon} alt="" width={56} height={56} />
      <h3>Assalam o Alaikum! I am Nova, your AI assistant.</h3>
      <p className="muted">
        Ask me about PSX stocks, sectors and the market. I answer from our own data and AI model, in English or Roman Urdu.
      </p>
      <div className="chat-suggestions">
        {SUGGESTIONS.map((s) => <button key={s} onClick={() => onPick(s)}>{s}</button>)}
      </div>
    </div>
  );
}

function BotMessage({ m, onRate, followups, onPick }: {
  m: Message; onRate: (id: string, f: "up" | "down") => void; followups?: string[]; onPick: (q: string) => void;
}) {
  const [copied, setCopied] = useState(false);
  const copy = () => {
    navigator.clipboard?.writeText(m.text).then(() => { setCopied(true); setTimeout(() => setCopied(false), 1500); }).catch(() => {});
  };
  return (
    <div className="msg bot">
      <img className="avatar" src={icon} alt="" />
      <div className="msg-body">
        <div className={`bubble${m.error ? " error" : ""}`}>
          <RichText text={m.text} />
          {m.data?.blocks.map((b, i) => <ChatTableView key={i} table={b} />)}
          {m.data?.disclaimer && <div className="chat-disclaimer">{m.data.disclaimer}</div>}
        </div>
        <div className="msg-meta">
          <span>{clock(m.at)}</span>
          {m.data && <span>· data {date(m.data.as_of)}{m.data.source.startsWith("llm:") && " · AI-generated"}</span>}
          <button onClick={copy} title="Copy">{copied ? <Check size={14} /> : <Copy size={14} />}</button>
          <button className={m.feedback === "up" ? "on" : ""} onClick={() => onRate(m.id, "up")} title="Helpful"><ThumbsUp size={14} /></button>
          <button className={m.feedback === "down" ? "on" : ""} onClick={() => onRate(m.id, "down")} title="Not helpful"><ThumbsDown size={14} /></button>
        </div>
        {followups && followups.length > 0 && (
          <div className="chat-suggestions small-chips">
            {followups.map((f) => <button key={f} onClick={() => onPick(f)}>{f}</button>)}
          </div>
        )}
      </div>
    </div>
  );
}

/** Paragraphs, line breaks and **bold**; nothing else is interpreted. */
function RichText({ text }: { text: string }) {
  return (
    <>
      {text.split(/\n{2,}/).map((para, i) => (
        <p key={i}>
          {para.split("\n").map((line, j) => (
            <Fragment key={j}>
              {j > 0 && <br />}
              {line.split(/(\*\*[^*]+\*\*)/).map((part, k) =>
                part.startsWith("**") && part.endsWith("**") ? <b key={k}>{part.slice(2, -2)}</b> : part,
              )}
            </Fragment>
          ))}
        </p>
      ))}
    </>
  );
}

function ChatTableView({ table }: { table: ChatTable }) {
  const numeric = (kind: string) => !["symbol", "text", "signal"].includes(kind);
  return (
    <div className="chat-table">
      {table.title && <div className="chat-table-title">{table.title}</div>}
      <div style={{ overflowX: "auto" }}>
        <table>
          {table.columns.some((c) => c.label) && (
            <thead>
              <tr>{table.columns.map((c) => <th key={c.key} className={numeric(c.kind) ? "num" : ""}>{c.label}</th>)}</tr>
            </thead>
          )}
          <tbody>
            {table.rows.map((r, i) => (
              <tr key={i}>
                {table.columns.map((c) => (
                  <td key={c.key} className={numeric(c.kind) ? "num" : ""}>{cell(c.kind, r[c.key])}</td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}

function cell(kind: string, v: string | number | null | undefined): ReactNode {
  if (v == null || v === "") return <span className="muted">–</span>;
  switch (kind) {
    case "symbol": return <Link to={`/stocks/${v}`}><b>{v}</b></Link>;
    case "price": return price(Number(v));
    case "pct": return <Change value={Number(v)} />;
    case "signed": return <span className={Number(v) >= 0 ? "up" : "down"}>{signed(Number(v))}</span>;
    case "score": return `${Math.round(Number(v))}/100`;
    case "signal": return <span className={`label-pill ${labelClass(String(v))}`}>{String(v)}</span>;
    case "int": return Number(v).toLocaleString();
    case "ratio": return Number(v).toFixed(1);
    default: return String(v);
  }
}
