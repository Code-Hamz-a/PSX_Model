import { Check, Copy, Mic, Paperclip, Plus, SendHorizontal, ThumbsDown, ThumbsUp } from "lucide-react";
import { Fragment, type ReactNode, useEffect, useRef, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { useChat } from "../api/hooks";
import type { ChatResponse, ChatTable } from "../api/types";
import { HealthBadge } from "../components/HealthBadge";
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
      <header className="chat-head">
        <div className="chat-head-text">
          <h1>Nova</h1>
          <div>AI assistant for PSX stocks, sectors and the market</div>
        </div>
        {messages.length > 0 && (
          <button className="btn-ghost" onClick={() => setMessages([])}><Plus size={15} /> New chat</button>
        )}
      </header>

      <div className="chat-scroll" ref={listRef}>
        <div className="chat-thread">
          {messages.length === 0 && !chat.isPending && <Welcome onPick={send} />}
          {messages.map((m) =>
            m.role === "user" ? (
              <div key={m.id} className="turn user">
                <div className="user-msg" title={clock(m.at)}>{m.text}</div>
              </div>
            ) : (
              <BotMessage key={m.id} m={m} onRate={rate} onPick={send}
                followups={m.id === lastBot?.id && !chat.isPending ? m.data?.followups : undefined} />
            ),
          )}
          {chat.isPending && (
            <div className="turn bot">
              <div className="thinking"><span /><span /><span /> Analyzing market data...</div>
            </div>
          )}
        </div>
      </div>

      <div className="chat-dock">
        <Composer value={draft} onChange={setDraft} onSend={() => send(draft)} busy={chat.isPending} />
        <div className="chat-foot">Nova answers from StockNova's own PSX data and AI model. Not investment advice.</div>
      </div>
    </div>
  );
}

function Composer({ value, onChange, onSend, busy }: {
  value: string; onChange: (v: string) => void; onSend: () => void; busy: boolean;
}) {
  const ref = useRef<HTMLTextAreaElement>(null);
  // Grow with the text, up to the CSS max-height.
  useEffect(() => {
    const el = ref.current;
    if (!el) return;
    el.style.height = "auto";
    el.style.height = `${el.scrollHeight}px`;
  }, [value]);
  return (
    <form className="composer" onSubmit={(e) => { e.preventDefault(); onSend(); }} onClick={() => ref.current?.focus()}>
      <textarea
        ref={ref}
        rows={1}
        value={value}
        autoFocus
        aria-label="Message"
        placeholder="Type your message here..."
        onChange={(e) => onChange(e.target.value)}
        onKeyDown={(e) => {
          if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); onSend(); }
        }}
      />
      <div className="composer-bar">
        <button type="button" className="composer-tool" disabled title="Attachments are not available yet" aria-label="Attach a file">
          <Paperclip size={20} />
        </button>
        <button type="button" className="composer-tool" disabled title="Voice input is not available yet" aria-label="Voice input">
          <Mic size={20} />
        </button>
        <button type="submit" className="composer-send" disabled={!value.trim() || busy} aria-label="Send">
          <SendHorizontal size={20} />
        </button>
      </div>
    </form>
  );
}

/** First message of an empty chat, with questions to start from. */
function Welcome({ onPick }: { onPick: (q: string) => void }) {
  return (
    <div className="chat-welcome">
      <h2>Assalam o Alaikum! I am Nova.</h2>
      <p>Ask me about PSX stocks, sectors and the market, in English or Roman Urdu. I answer from our own data and AI model.</p>
      <div className="chat-suggestions">
        {SUGGESTIONS.map((q) => <button key={q} onClick={() => onPick(q)}>{q}</button>)}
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
    <div className="turn bot">
      <div className={`bot-text${m.error ? " error" : ""}`}>
        <RichText text={m.text} />
        {m.data?.blocks.map((b, i) => <ChatTableView key={i} table={b} />)}
        {m.data?.disclaimer && <div className="chat-disclaimer">{m.data.disclaimer}</div>}
      </div>
      <div className="msg-meta">
        <button onClick={copy} title="Copy">{copied ? <Check size={14} /> : <Copy size={14} />}</button>
        <button className={m.feedback === "up" ? "on" : ""} onClick={() => onRate(m.id, "up")} title="Helpful"><ThumbsUp size={14} /></button>
        <button className={m.feedback === "down" ? "on" : ""} onClick={() => onRate(m.id, "down")} title="Not helpful"><ThumbsDown size={14} /></button>
        <span className="meta-text">{clock(m.at)}{m.data && <> · data {date(m.data.as_of)}</>}</span>
      </div>
      {followups && followups.length > 0 && (
        <div className="chat-suggestions">
          {followups.map((f) => <button key={f} onClick={() => onPick(f)}>{f}</button>)}
        </div>
      )}
    </div>
  );
}

/** A small, safe subset of Markdown: paragraphs, line breaks, "- " and "1. " lists, **bold**
 * and [text](https://...) links. Nothing else is interpreted, and no HTML is rendered. */
function RichText({ text }: { text: string }) {
  return <>{text.split(/\n{2,}/).map((block, i) => <Block key={i} text={block} />)}</>;
}

function Block({ text }: { text: string }) {
  const out: ReactNode[] = [];
  let para: string[] = [];
  let list: { ordered: boolean; items: string[] } | null = null;
  const flushPara = () => {
    if (!para.length) return;
    const lines = para;
    out.push(<p key={out.length}>{lines.map((l, j) => <Fragment key={j}>{j > 0 && <br />}<Inline text={l} /></Fragment>)}</p>);
    para = [];
  };
  const flushList = () => {
    if (!list) return;
    const items = list.items.map((l, j) => <li key={j}><Inline text={l} /></li>);
    out.push(list.ordered ? <ol key={out.length}>{items}</ol> : <ul key={out.length}>{items}</ul>);
    list = null;
  };
  for (const line of text.split("\n")) {
    const bullet = /^\s*[-*•]\s+(.*)$/.exec(line);
    const numbered = /^\s*\d+[.)]\s+(.*)$/.exec(line);
    const item = bullet ?? numbered;
    if (item) {
      flushPara();
      if (list && list.ordered !== !bullet) flushList();
      list ??= { ordered: !bullet, items: [] };
      list.items.push(item[1]);
    } else {
      flushList();
      para.push(line);
    }
  }
  flushPara();
  flushList();
  return <>{out}</>;
}

function Inline({ text }: { text: string }) {
  return (
    <>
      {text.split(/(\*\*[^*]+\*\*|\[[^\]]+\]\(https?:\/\/[^)\s]+\))/).map((part, k) => {
        if (part.startsWith("**") && part.endsWith("**")) return <b key={k}>{part.slice(2, -2)}</b>;
        const link = /^\[([^\]]+)\]\((https?:\/\/[^)\s]+)\)$/.exec(part);
        if (link) return <a key={k} href={link[2]} target="_blank" rel="noopener noreferrer">{link[1]}</a>;
        return part;
      })}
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
                  <td key={c.key} className={numeric(c.kind) ? "num" : c.kind === "text" ? "wrap" : ""}>{cell(c.kind, r[c.key])}</td>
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
    case "health": return <HealthBadge s={String(v)} />;
    default: return String(v);
  }
}
