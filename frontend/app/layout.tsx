import "./globals.css";
import type { Metadata } from "next";
import type { ReactNode } from "react";

export const metadata: Metadata = {
  title: "Media Buying AI",
  description: "Enterprise campaign analytics & AI recommendations",
};

const NAV = [
  { href: "/", label: "Executive KPIs" },
  { href: "/health", label: "Campaign Health" },
  { href: "/geo", label: "Geographic" },
  { href: "/segments", label: "Segments" },
  { href: "/chat", label: "AI Chat" },
  { href: "/login", label: "Login" },
];

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="en">
      <body>
        <div className="flex min-h-screen">
          <aside className="w-60 border-r border-border p-5 hidden md:block">
            <div className="hero text-xl font-extrabold mb-6">🚀 Media Buying AI</div>
            <nav className="space-y-2">
              {NAV.map((n) => (
                <a key={n.href} href={n.href}
                   className="block px-3 py-2 rounded-lg hover:bg-border transition">
                  {n.label}
                </a>
              ))}
            </nav>
          </aside>
          <main className="flex-1 p-8">{children}</main>
        </div>
      </body>
    </html>
  );
}
