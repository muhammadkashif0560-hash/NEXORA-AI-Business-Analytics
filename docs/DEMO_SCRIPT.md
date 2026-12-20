# Judges Demo Script (7 minutes)

**0:00 Hook (30s)** — "Business owners drown in dashboards. NEXORA AI is a team of 5 AI analysts coordinated by an orchestrator that tells you what to do, proves it with data, and acts only with your approval."

**0:30 Dashboard (1 min)** — Open *Overview*. Point out: KPIs come from the database; red AI alerts (best-seller stock-outs, declining products, at-risk customers).

**1:30 AI Command Center (2 min)** — Click the chip *"Our profit is not growing. What should we do?"*
1. Show the **Orchestrator workflow** (step trace with timings) and **which agents were selected and why**.
2. Show each **agent's analysis + evidence** (real numbers: Smart Watch revenue collapse, margin, ROAS).
3. Show the **combined report + prioritised recommendations**.
4. Try the Hindi chip *"ग्राहकों को बनाए रखने के लिए क्या करें?"* — multilingual.

**3:30 Approval-controlled operation (1.5 min)** — In section 6 click **Approve** on *Restock Wireless Earbuds Pro*. Message shows stock increased and expense recorded.

**5:00 Updated data (1 min)** — Open *Inventory*: Earbuds stock updated, status improved. Open *Finance*/*Approvals*: audit trail (who/when/result). Optionally *Reject* a campaign pause to show nothing changes.

**6:00 Why we win (1 min)** — Explainable (evidence for every claim), safe (human-in-the-loop, double-approval blocked), reliable (works without Gemini via fallback), real DB (Supabase), tested (10 automated tests + Postman collection), CSV import with validation.

**Backup plan:** if Wi-Fi/Gemini fails, the system silently switches to rule-based mode; if the backend sleeps, open `/api/health` first.
