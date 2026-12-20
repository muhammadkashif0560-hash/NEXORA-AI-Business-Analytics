"use client";
import { ResponsiveContainer, BarChart, Bar, XAxis, YAxis, Tooltip, CartesianGrid, Legend } from "recharts";
import { useApi } from "../../lib/api"; import { Gate, Kpis, Card, PageHead, Insights, Badge, fmt } from "../../components/ui";
const ax = { stroke: "#93a0c4", fontSize: 11 }, tip = { contentStyle: { background: "#121a30", border: "1px solid #243055", borderRadius: 8 } };
export default function Inventory() {
  const s = useApi("/api/inventory"), d = s.data;
  return <Gate s={s}>{d && <>
    <PageHead title="Inventory Intelligence" summary={d.summary} /><Kpis list={d.kpis} />
    <Card title="Stock vs reorder level"><div className="chart"><ResponsiveContainer><BarChart data={d.charts.stock_levels}><CartesianGrid stroke="#243055" /><XAxis dataKey="name" {...ax} interval={0} angle={-25} textAnchor="end" height={70} /><YAxis {...ax} /><Tooltip {...tip} /><Legend /><Bar dataKey="stock" fill="#06b6d4" /><Bar dataKey="reorder_level" fill="#f59e0b" /></BarChart></ResponsiveContainer></div></Card>
    <Card title="Stock health & restock suggestions"><div className="tw"><table><thead><tr><th>Product</th><th>Status</th><th>Stock</th><th>Sold/day</th><th>Days cover</th><th>Lead (d)</th><th>Suggested qty</th><th>Restock cost</th></tr></thead><tbody>
      {[...d.charts.stock_levels].sort((a, b) => a.days_cover - b.days_cover).map((i) => <tr key={i.product_id}><td>{i.name}</td><td><Badge t={i.status} /></td><td>{i.stock}</td><td>{i.daily_velocity}</td><td>{i.days_cover >= 999 ? "∞" : i.days_cover}</td><td>{i.lead_days}</td><td>{i.suggested_qty || "-"}</td><td>{i.restock_cost ? fmt(i.restock_cost) : "-"}</td></tr>)}</tbody></table></div></Card>
    <Insights data={d} />
  </>}</Gate>;
}
