# Deploy NEXORA AI as a public website (and make it findable on Google)

## 1. Database (free) — Supabase
Create project -> copy Postgres connection string (use the "Transaction pooler" URI).

## 2. Backend (free tier) — Render
1. Push the repo to GitHub (never commit `.env`).
2. Render -> New -> Blueprint -> select repo (uses `render.yaml`).
3. Set env vars: `GEMINI_API_KEY`, `DATABASE_URL`, `FRONTEND_ORIGINS=https://<your-frontend-url>`.
4. Test: `https://<backend>.onrender.com/api/health`. (Free tier sleeps; open it 2 minutes before the demo.)

## 3. Frontend — Vercel
1. Vercel -> New Project -> import repo -> Root Directory `frontend`.
2. Env vars: `NEXT_PUBLIC_API_URL=https://<backend>.onrender.com`, `NEXT_PUBLIC_SITE_URL=https://<your-domain>`.
3. Deploy -> you get `https://nexora-ai-xxxx.vercel.app`. Add a custom domain (e.g. `nexora-ai.com`) in Vercel -> Domains.

## 4. Appear in Google Search
The site already ships `robots.txt`, `sitemap.xml`, page titles, descriptions and Open Graph tags.
1. Open https://search.google.com/search-console -> Add property -> your URL -> verify (DNS or HTML tag).
2. Submit `https://<your-domain>/sitemap.xml`; click "Request indexing" for the home page.
3. Share the link on LinkedIn/GitHub README (backlinks speed discovery).
Google normally needs a few days to weeks to index; nobody can force instant ranking. A unique name ("NEXORA AI" + your team name) helps you rank for your own name.
