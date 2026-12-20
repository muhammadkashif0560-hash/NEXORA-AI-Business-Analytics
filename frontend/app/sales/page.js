"use client";
import { ResponsiveContainer, LineChart, Line, XAxis, YAxis, Tooltip, CartesianGrid, BarChart, Bar, PieChart, Pie, Cell, Legend } from "recharts";
import { useApi } from "../../lib/api"; import { Gate, Kpis, Card, PageHead, Insights, Badge, fmt, COLORS } from "../../components/ui";
const ax = { stroke: "#93a0c4", fontSize: 11 }, tip = { contentStyle: { background: "#121a30", border: "1px solid #243055", borderRadius: 8 } };
export default function Sales() {
  const s = useApi("/api/sales"), d = s.data;
  return <Gate s={s}>{d && <>
    <PageHead title="Sales Intelligence" summary={d.summary} /><Kpis list={d.kpis} />
    <div className="grid2">
      <Card title="Revenue trend (30-day periods)"><div className="chart"><ResponsiveContainer><LineChart data={d.charts.revenue_trend}><CartesianGrid stroke="#243055" /><XAxis dataKey="label" {...ax} /><YAxis {...ax} tickFormatter={fmt} /><Tooltip {...tip} formatter={(v) => fmt(v)} /><Line dataKey="revenue" stroke="#6366f1" strokeWidth={3} dot /></LineChart></ResponsiveContainer></div></Card>
      <Card title="Revenue by channel"><div className="chart"><ResponsiveContainer><PieChart><Pie data={d.charts.channels} dataKey="revenue" nameKey="name" outerRadius={90} label>{d.charts.channels.map((_, i) => <Cell key={i} fill={COLORS[i % 7]} />)}</Pie><Tooltip {...tip} formatter={(v) => fmt(v)} /><Legend /></PieChart></ResponsiveContainer></div></Card>
    </div>
    <Card title="Product performance (last 30d vs previous 30d)"><div className="tw"><table><thead><tr><th>Product</th><th>Revenue</th><th>Previous</th><th>Change</th><th>Units</th></tr></thead><tbody>{d.charts.all_products.map((p) => <tr key={p.name}><td>{p.name}</td><td>{fmt(p.revenue)}</td><td>{fmt(p.prev)}</td><td className={p.growth >= 0 ? "good" : "bad"}>{p.growth > 0 ? "+" : ""}{p.growth}%</td><td>{p.units}</td></tr>)}</tbody></table></div></Card>
    <Insights data={d} />
  </>}</Gate>;
}
