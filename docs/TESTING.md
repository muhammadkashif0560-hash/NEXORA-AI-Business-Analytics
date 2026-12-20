# Test Plan & Results (QA — Urooj)

Automated: `cd backend && python -m unittest discover -s tests -v` -> **10/10 passed** (author's run). API: import `postman/nexora.postman_collection.json` and run the collection.

| ID | Area | Test | Expected | Result |
|---|---|---|---|---|
| T01 | Data | Seed creates 12 products, >800 orders, no orphan order_items | counts match | PASS (auto) |
| T02 | Calc | Sales revenue (30d) equals independent SQL SUM | equal | PASS (auto) |
| T03 | Calc | Finance net profit KPI present; gross profit = revenue - COGS | consistent | PASS (auto) |
| T04 | Agent | Inventory flags Wireless Earbuds Pro & Gaming Mouse | in restock actions | PASS (auto) |
| T05 | Agent | Marketing proposes only "pause" for ROAS < 1.5 | pause only | PASS (auto) |
| T06 | Contract | All 5 agents return agent,title,summary,kpis,insights,recommendations,evidence,charts,actions | keys present | PASS (auto) |
| T07 | Router | "low on stock" -> inventory; "profit falling" includes finance; broad -> 5 agents; Hindi stock query -> inventory | as expected | PASS (auto) |
| T08 | Workflow | Full run creates report + approvals; approve increases stock; second approve blocked; no duplicate proposals | as expected | PASS (auto) |
| T09 | Approval | Reject leaves campaign active | unchanged | PASS (auto) |
| T10 | Import | Bad CSV inserts 0 rows & lists errors; missing column rejected; good CSV inserted | as expected | PASS (auto) |
| M01 | API | GET /api/health, /dashboard, /sales, /finance, /inventory, /customers, /marketing return 200 | 200 | Run in Postman |
| M02 | API | POST /api/ai/query with 2-char query | 422 | Run in Postman |
| M03 | API | POST /api/approvals/{id}/approve twice | 200 then 409 | Run in Postman |
| M04 | API | GET /api/workflows/99999 | 404 | Run in Postman |
| M05 | API | With `API_KEY` set, request without header | 401 | Manual |
| F01 | UI | Every sidebar link opens; active item highlighted | pass | Manual |
| F02 | UI | Stop backend -> pages show error box with Retry | error shown | Manual |
| F03 | UI | Command Center: example chips run; trace, agents, report, approvals show | pass | Manual |
| F04 | UI | Approve in Command Center -> Inventory page shows new stock | updated | Manual |
| F05 | UI | Mobile width (<860px): hamburger menu works, no horizontal page scroll | pass | Manual |
| E01 | E2E | Run the 7-step Judges Demo (docs/DEMO_SCRIPT.md) twice from reset (`POST /api/admin/reset-demo`) | repeatable | Manual |
| E02 | Resilience | Remove GEMINI_API_KEY -> Command Center still works (planner: rule-based) | works | Manual |

Bug template: ID, severity (Critical/High/Medium/Low), steps, expected, actual, screenshot, owner.
Known limitation: the frontend could not be compiled in the build sandbox (no internet); run `npm install && npm run build` once and fix any environment-specific warning.
