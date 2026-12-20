import "./globals.css"; import Shell from "../components/Shell";
const site = process.env.NEXT_PUBLIC_SITE_URL || "http://localhost:3000";
export const metadata = {
  metadataBase: new URL(site),
  title: { default: "NEXORA AI - Autonomous Multi-Agent Business Intelligence Platform", template: "%s | NEXORA AI" },
  description: "NEXORA AI is a multi-agent business intelligence and management platform: an AI orchestrator coordinates sales, finance, inventory, customer and marketing agents to give data-driven recommendations with human approval.",
  keywords: ["NEXORA AI", "multi-agent AI", "business intelligence", "AI dashboard", "Gemini", "inventory forecasting", "sales analytics"],
  openGraph: { title: "NEXORA AI", description: "Multi-agent AI business intelligence platform", type: "website", url: site },
  robots: { index: true, follow: true },
};
export default function Root({ children }) { return <html lang="en"><body><Shell>{children}</Shell></body></html>; }
