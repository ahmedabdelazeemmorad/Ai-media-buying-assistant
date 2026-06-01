"use client";

import { useState } from "react";
import { chat } from "@/lib/api";

interface Msg { role: "user" | "assistant"; content: string; }

export default function ChatPage() {
  const [messages, setMessages] = useState<Msg[]>([
    { role: "assistant", content: "Ask me how to improve CTR, lower CPC, or pick a posting time." },
  ]);
  const [input, setInput] = useState("");
  const [busy, setBusy] = useState(false);

  async function send() {
    if (!input.trim()) return;
    const q = input;
    setMessages((m) => [...m, { role: "user", content: q }]);
    setInput("");
    setBusy(true);
    try {
      const res = await chat(q);
      setMessages((m) => [...m, { role: "assistant", content: res.answer }]);
    } catch (e: any) {
      setMessages((m) => [...m, { role: "assistant", content: `Error: ${e.message}` }]);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="max-w-3xl mx-auto">
      <h1 className="hero text-3xl font-extrabold mb-6">AI Chat Assistant</h1>
      <div className="card space-y-3 mb-4 min-h-[400px]">
        {messages.map((m, i) => (
          <div key={i} className={m.role === "user" ? "text-right" : "text-left"}>
            <span className={`inline-block px-3 py-2 rounded-xl ${
              m.role === "user" ? "bg-accent" : "bg-border"}`}>
              {m.content}
            </span>
          </div>
        ))}
      </div>
      <div className="flex gap-2">
        <input className="flex-1 bg-panel border border-border rounded-lg p-3"
               value={input} placeholder="Ask the assistant…"
               onChange={(e) => setInput(e.target.value)}
               onKeyDown={(e) => e.key === "Enter" && send()} />
        <button onClick={send} disabled={busy}
                className="bg-accent rounded-lg px-5 font-semibold disabled:opacity-50">
          {busy ? "…" : "Send"}
        </button>
      </div>
    </div>
  );
}
