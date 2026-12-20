"use client";
import { ResponsiveContainer, ComposedChart, Bar, Line, XAxis, YAxis, Tooltip, CartesianGrid, PieChart, Pie, Cell, Legend, BarChart } from "recharts";
import { useApi } from "../../lib/api"; import { Gate, Kpis, Card, PageHead, Insights, fmt, COLORS } from "../../components/ui";
const ax = { stroke: "#93a0c4", fontSize: 11 }, tip = { contentStyle: { background: "#121a30", border: "1px solid #243055", borderRadius: 8 } };
export default function Finance() {
  const s = useApi("/api/finance"), d = s.data;
  return <Gate s={s}>{d && <>
    <PageHead title="Financial Intelligence" summary={d.summary} /><Kpis list={d.kpis} />
    <div className="grid2">
      <Card title="Profit & loss trend"><div className="chart"><ResponsiveContainer><ComposedChart data={d.charts.pnl_trend}><CartesianGrid stroke="#243055" /><XAxis dataKey="label" {...ax} /><YAxis {...ax} tickFormatter={fmt} /><Tooltip {...tip} formatter={(v) => fmt(v)} /><Legend /><Bar dataKey="revenue" fill="#6366f1" /><Bar dataKey="opex" fill="#f59e0b" /><Line dataKey="profit" stroke="#10b981" strokeWidth={3} /></ComposedChart></ResponsiveContainer></div></Card>
      <Card title="Operating expenses (30d)"><div className="chart"><ResponsiveContainer><PieChart><Pie data={d.charts.expenses} dataKey="value" nameKey="name" outerRadius={90} label>{d.charts.expenses.map((_, i) => <Cell key={i} fill={COLORS[i % 7]} />)}</Pie><Tooltip {...tip} formatter={(v) => fmt(v)} /><Legend /></PieChart></ResponsiveContainer></div></Card>
    </div>
    <Card title="Gross margin by category (%)"><div className="chart"><ResponsiveContainer><BarChart data={d.charts.category_margin}><CartesianGrid stroke="#243055" /><XAxis dataKey="name" {...ax} /><YAxis {...ax} unit="%" /><Tooltip {...tip} /><Bar dataKey="margin" fill="#10b981" radius={4} /></BarChart></ResponsiveContainer></div></Card>
    <Insights data={d} />
  </>}</Gate>;
}
