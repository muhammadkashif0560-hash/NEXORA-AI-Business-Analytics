# API Contract (base: /api, optional header `X-API-Key`)
| Method | Path | Returns |
|---|---|---|
| GET | /health | status, database type, gemini on/off |
| GET | /dashboard | kpis, revenue_trend, daily, top_products, channels, alerts, pending_approvals, summaries |
| GET | /sales /finance /inventory /customers /marketing | Agent result: `{agent,title,summary,kpis[],insights[],recommendations[],evidence[],charts{},actions[]}` |
| POST | /ai/query `{query}` | `{id,query,planner,trace[],agents[],report,approvals[]}` |
| GET | /workflows, /workflows/{id} | history of AI runs |
| GET | /approvals?status=pending\|approved\|rejected | proposals + audit trail |
| POST | /approvals/{id}/approve \| /reject | `{id,status,result_note}`; 404 unknown, 409 already decided |
| POST | /import/{products\|customers\|transactions} (multipart `file`) | `{inserted,errors[]}`; 422 on any invalid row (nothing inserted) |
| POST | /admin/reset-demo | re-seed demo data |
CSV columns — products: name,category,price,cost[,sku,stock,reorder_level,lead_days]; customers: name[,email,city,joined_date]; transactions: txn_date,type(income|expense),category,amount[,description].
