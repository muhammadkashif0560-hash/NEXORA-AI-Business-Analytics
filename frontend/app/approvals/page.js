"use client";
import { useState } from "react"; import { useApi, api } from "../../lib/api"; import { Gate, Card, PageHead, Badge } from "../../components/ui";
export default function Approvals() {
  const s = useApi("/api/approvals"), [msg, setMsg] = useState(""), [busy, setBusy] = useState(0);
  const act = async (id, verb) => { setBusy(id); try { const r = await api(`/api/approvals/${id}/${verb}`, { method: "POST" }); setMsg(`#${id} ${r.status}: ${r.result_note}`); s.reload(); } catch (e) { setMsg("Error: " + e.message); } setBusy(0); };
  return <Gate s={s}><PageHead title="Approval Center" summary="AI agents only propose. Nothing changes in your data until a human approves." />
    {msg && <div className="toast">{msg} — see the Inventory / Marketing pages for the updated data.</div>}
    <Card title="Proposed actions"><div className="tw"><table><thead><tr><th>#</th><th>Action</th><th>Status</th><th>Result</th><th></th></tr></thead><tbody>
      {(s.data || []).map((a) => <tr key={a.id}><td>{a.id}</td><td style={{ whiteSpace: "normal", maxWidth: 420 }}>{a.title}<br /><small style={{ color: "#93a0c4" }}>{a.payload.reason}</small></td><td><Badge t={a.status} /></td><td style={{ whiteSpace: "normal", maxWidth: 300 }}>{a.result_note || "-"}</td>
        <td>{a.status === "pending" && <div className="acts"><button className="btn ok" disabled={busy === a.id} onClick={() => act(a.id, "approve")}>Approve</button><button className="btn no" disabled={busy === a.id} onClick={() => act(a.id, "reject")}>Reject</button></div>}</td></tr>)}
      {s.data?.length === 0 && <tr><td colSpan={5}>No proposals yet. Ask the AI Command Center a question.</td></tr>}</tbody></table></div></Card></Gate>;
}
