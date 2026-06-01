"use client";

import { useState } from "react";
import { login } from "@/lib/api";

export default function LoginPage() {
  const [email, setEmail] = useState("admin@example.com");
  const [password, setPassword] = useState("admin12345");
  const [msg, setMsg] = useState<string | null>(null);

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setMsg(null);
    try {
      const res = await login(email, password);
      setMsg(`Logged in as ${res.role}. Redirecting…`);
      setTimeout(() => (window.location.href = "/"), 700);
    } catch (err: any) {
      setMsg(err.message);
    }
  }

  return (
    <div className="max-w-md mx-auto mt-16">
      <h1 className="hero text-3xl font-extrabold mb-6">Sign in</h1>
      <form onSubmit={submit} className="card space-y-4">
        <div>
          <label className="text-sm text-slate-400">Email</label>
          <input className="w-full bg-bg border border-border rounded-lg p-2 mt-1"
                 value={email} onChange={(e) => setEmail(e.target.value)} />
        </div>
        <div>
          <label className="text-sm text-slate-400">Password</label>
          <input type="password" className="w-full bg-bg border border-border rounded-lg p-2 mt-1"
                 value={password} onChange={(e) => setPassword(e.target.value)} />
        </div>
        <button className="w-full bg-accent rounded-lg py-2 font-semibold hover:opacity-90">
          Sign in
        </button>
        {msg && <p className="text-sm text-slate-300">{msg}</p>}
      </form>
      <p className="text-slate-500 text-sm mt-3">Default seed admin: admin@example.com / admin12345</p>
    </div>
  );
}
