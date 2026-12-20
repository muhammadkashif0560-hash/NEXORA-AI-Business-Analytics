"use client";
import { ResponsiveContainer, BarChart, Bar, XAxis, YAxis, Tooltip, CartesianGrid, Legend } from "recharts";
import { useApi } from "../../lib/api"; import { Gate, Kpis, Card, PageHead, Insights, Badge, fmt } from "../../components/ui";
const ax = { stroke: "#93a0c4", fontSize: 11 }, tip = { contentStyle: { background: "#121a30", border: "1px solid #243055", borderRadius: 8 } };
export default function Marketing() {
  const s = useApi("/api/marketing"), d = s.data;
  return <Gate s={s}>{d && <>
    <PageHead title="Marketing Strategy" summary={d.summary} /><Kpis list={d.kpis} />
    <Card title="Spend vs attributed revenue by campaign"><div className="chart"><ResponsiveContainer><BarChart data={d.charts.campaigns}><CartesianGrid stroke="#243055" /><XAxis dataKey="name" {...ax} interval={0} angle={-20} textAnchor="end" height={80} /><YAxis {...ax} tickFormatter={fmt} /><Tooltip {...tip} formatter={(v) => fmt(v)} /><Legend /><Bar dataKey="spend" fill="#f59e0b" /><Bar dataKey="revenue" fill="#10b981" /></BarChart></ResponsiveContainer></div></Card>
    <Card title="Campaign scorecard"><div className="tw"><table><thead><tr><th>Campaign</th><th>Channel</th><th>Spend</th><th>Revenue</th><th>ROAS</th><th>Status</th><th>AI verdict</th></tr></thead><tbody>{d.charts.campaigns.map((c) => <tr key={c.id}><td>{c.name}</td><td>{c.channel}</td><td>{fmt(c.spend)}</td><td>{fmt(c.revenue)}</td><td><b>{c.roas}x</b></td><td><Badge t={c.status} /></td><td><Badge t={c.verdict} /></td></tr>)}</tbody></table></div></Card>
    <Insights data={d} />
  </>}</Gate>;
}
