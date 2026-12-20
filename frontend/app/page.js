"use client";
import { ResponsiveContainer, AreaChart, Area, XAxis, YAxis, Tooltip, CartesianGrid, BarChart, Bar } from "recharts";
import Link from "next/link"; import { useApi } from "../lib/api"; import { Gate, Kpis, Card, PageHead, Badge, fmt, COLORS } from "../components/ui";
const ax = { stroke: "#93a0c4", fontSize: 11 }, tip = { contentStyle: { background: "#121a30", border: "1px solid #243055", borderRadius: 8 } };
export default function Overview() {
  const s = useApi("/api/dashboard");
  return <Gate s={s}>{s.data && <>
    <PageHead title="Business Overview" summary="Live KPIs computed from the database by five specialist AI agents." />
    <Kpis list={s.data.kpis} />
    {s.data.pending_approvals > 0 && <Link href="/approvals"><div className="toast" style={{ background: "rgba(245,158,11,.12)", borderColor: "#f59e0b", color: "#fcd34d" }}>⚠ {s.data.pending_approvals} AI-proposed action(s) waiting for your approval →</div></Link>}
    <div className="grid2">
      <Card title="Daily revenue - last 30 days"><div className="chart"><ResponsiveContainer><AreaChart data={s.data.daily}><defs><linearGradient id="g" x1="0" y1="0" x2="0" y2="1"><stop offset="5%" stopColor="#6366f1" stopOpacity={.5} /><stop offset="95%" stopColor="#6366f1" stopOpacity={0} /></linearGradient></defs><CartesianGrid stroke="#243055" /><XAxis dataKey="date" {...ax} /><YAxis {...ax} tickFormatter={fmt} /><Tooltip {...tip} formatter={(v) => fmt(v)} /><Area dataKey="revenue" stroke="#6366f1" fill="url(#g)" /></AreaChart></ResponsiveContainer></div></Card>
      <Card title="Top products (30d revenue)"><div className="chart"><ResponsiveContainer><BarChart data={s.data.top_products} layout="vertical" margin={{ left: 40 }}><CartesianGrid stroke="#243055" /><XAxis type="number" {...ax} tickFormatter={fmt} /><YAxis type="category" dataKey="name" width={130} {...ax} /><Tooltip {...tip} formatter={(v) => fmt(v)} /><Bar dataKey="revenue" fill="#06b6d4" radius={4} /></BarChart></ResponsiveContainer></div></Card>
    </div>
    <div className="grid2">
      <Card title="🔔 AI alerts (high priority)">{s.data.alerts.length ? s.data.alerts.map((a, i) => <div className="ins" key={i}><Badge t={a.agent} />{a.text}</div>) : "No critical alerts."}</Card>
      <Card title="Agent status">{Object.entries(s.data.summaries).map(([k, v]) => <div className="ins" key={k}><Badge t={k} />{v}</div>)}<div className="acts"><Link className="btn" href="/command-center">Ask the AI Command Center →</Link></div></Card>
    </div>
  </>}</Gate>;
}
