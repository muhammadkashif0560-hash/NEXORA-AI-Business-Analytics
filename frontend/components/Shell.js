"use client";
import Link from "next/link"; import { usePathname } from "next/navigation"; import { useState } from "react";
const NAV = [["/", "Overview", "▦"], ["/command-center", "AI Command Center", "✦"], ["/sales", "Sales", "↗"], ["/finance", "Finance", "$"], ["/inventory", "Inventory", "▤"], ["/customers", "Customers", "☺"], ["/marketing", "Marketing", "◎"], ["/approvals", "Approvals", "✔"]];
export default function Shell({ children }) {
  const p = usePathname(), [open, setOpen] = useState(false);
  return <div className="shell">
    <aside className={"side" + (open ? " open" : "")}>
      <div className="brand"><span className="logo">N</span><div><b>NEXORA AI</b><small>Autonomous Business Intelligence</small></div></div>
      <nav>{NAV.map(([h, l, i]) => <Link key={h} href={h} onClick={() => setOpen(false)} className={p === h ? "active" : ""}><span>{i}</span>{l}</Link>)}</nav>
      <div className="foot">5 AI agents online<br /><small>Orchestrated by Gemini</small></div>
    </aside>
    <div className="main"><div className="top"><button className="burger" onClick={() => setOpen(!open)}>☰</button><span>Nexora Mart · Live business data</span></div><main>{children}</main></div>
  </div>;
}
