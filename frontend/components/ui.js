"use client";
export const COLORS = ["#6366f1", "#06b6d4", "#10b981", "#f59e0b", "#ef4444", "#8b5cf6", "#ec4899"];
export const fmt = (n) => { const a = Math.abs(n); const s = a >= 1e6 ? (a / 1e6).toFixed(2) + "M" : a >= 1e4 ? (a / 1e3).toFixed(1) + "K" : Math.round(a).toLocaleString(); return (n < 0 ? "-" : "") + s; };
export function Loading({ label = "Loading live data..." }) { return <div className="state"><div className="spinner" />{label}</div>; }
export function ErrorBox({ error, onRetry }) {
  return <div className="state err"><b>Could not load data.</b><span>{error}</span><small>Is the backend running at {process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000"}?</small>{onRetry && <button className="btn" onClick={onRetry}>Retry</button>}</div>;
}
export function Gate({ s, children }) { if (s.loading) return <Loading />; if (s.error) return <ErrorBox error={s.error} onRetry={s.reload} />; return children; }
export function Kpi({ k }) {
  const up = k.delta > 0, good = k.delta == null ? null : (up === (k.good_when_up !== false));
  return <div className="kpi"><span>{k.label}</span><b>{k.value}</b>{k.delta != null && k.delta !== 0 && <em className={good ? "good" : "bad"}>{up ? "▲" : "▼"} {Math.abs(k.delta)}% vs prev 30d</em>}</div>;
}
export const Kpis = ({ list }) => <div className="kpis">{list.map((k) => <Kpi key={k.label} k={k} />)}</div>;
export const Card = ({ title, sub, children, span }) => <section className={"card" + (span ? " span" + span : "")}><h3>{title}</h3>{sub && <p className="sub">{sub}</p>}{children}</section>;
export const Badge = ({ t }) => <span className={"badge " + String(t).toLowerCase().replace(" ", "-")}>{t}</span>;
export function Insights({ data }) {
  return <div className="grid2">
    <Card title="AI Insights">{data.insights.map((i, n) => <div key={n} className={"ins " + i.severity}><Badge t={i.severity} />{i.text}</div>)}</Card>
    <Card title="Recommendations">{data.recommendations.map((r, n) => <div key={n} className="ins"><Badge t={r.priority} />{r.text}</div>)}
      {data.evidence?.length > 0 && <><h4>Supporting evidence</h4><ul className="ev">{data.evidence.map((e, n) => <li key={n}>{e}</li>)}</ul></>}</Card>
  </div>;
}
export const PageHead = ({ title, summary }) => <header className="phead"><h1>{title}</h1>{summary && <p>{summary}</p>}</header>;
