"use client";
import { ResponsiveContainer, BarChart, Bar, XAxis, YAxis, Tooltip, CartesianGrid, PieChart, Pie, Cell, Legend } from "recharts";
import { useApi } from "../../lib/api"; import { Gate, Kpis, Card, PageHead, Insights, Badge, fmt, COLORS } from "../../components/ui";
const ax = { stroke: "#93a0c4", fontSize: 11 }, tip = { contentStyle: { background: "#121a30", border: "1px solid #243055", borderRadius: 8 } };
export default function Customers() {
  const s = useApi("/api/customers"), d = s.data;
  return <Gate s={s}>{d && <>
    <PageHead title="Customer Intelligence" summary={d.summary} /><Kpis list={d.kpis} />
    <div className="grid2">
      <Card title="Customer segments"><div className="chart"><ResponsiveContainer><PieChart><Pie data={d.charts.segments} dataKey="count" nameKey="name" outerRadius={90} label>{d.charts.segments.map((_, i) => <Cell key={i} fill={COLORS[i % 7]} />)}</Pie><Tooltip {...tip} /><Legend /></PieChart></ResponsiveContainer></div></Card>
      <Card title="Revenue by city"><div className="chart"><ResponsiveContainer><BarChart data={d.charts.cities}><CartesianGrid stroke="#243055" /><XAxis dataKey="name" {...ax} /><YAxis {...ax} tickFormatter={fmt} /><Tooltip {...tip} formatter={(v) => fmt(v)} /><Bar dataKey="revenue" fill="#8b5cf6" radius={4} /></BarChart></ResponsiveContainer></div></Card>
    </div>
    <div className="grid2">
      <Card title="Top customers"><div className="tw"><table><thead><tr><th>Name</th><th>City</th><th>Orders</th><th>Revenue</th><th>Segment</th></tr></thead><tbody>{d.charts.top_customers.map((c) => <tr key={c.id}><td>{c.name}</td><td>{c.city}</td><td>{c.orders}</td><td>{fmt(c.revenue)}</td><td><Badge t={c.segment} /></td></tr>)}</tbody></table></div></Card>
      <Card title="At-risk customers (win-back targets)"><div className="tw"><table><thead><tr><th>Name</th><th>Orders</th><th>Value</th><th>Days silent</th></tr></thead><tbody>{d.charts.at_risk.map((c) => <tr key={c.id}><td>{c.name}</td><td>{c.orders}</td><td>{fmt(c.revenue)}</td><td className="bad">{c.recency_days}</td></tr>)}</tbody></table></div></Card>
    </div>
    <Insights data={d} />
  </>}</Gate>;
}
