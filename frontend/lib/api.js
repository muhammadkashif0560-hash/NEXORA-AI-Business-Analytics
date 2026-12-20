"use client";
import { useEffect, useState, useCallback } from "react";
export const API = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";
const headers = () => ({ "Content-Type": "application/json", ...(process.env.NEXT_PUBLIC_API_KEY ? { "X-API-Key": process.env.NEXT_PUBLIC_API_KEY } : {}) });
export async function api(path, opts = {}) {
  const r = await fetch(API + path, { ...opts, headers: headers() });
  const data = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error(typeof data.detail === "string" ? data.detail : data.detail?.errors?.join("; ") || data.error || `Request failed (${r.status})`);
  return data;
}
export function useApi(path) {
  const [data, setData] = useState(null), [error, setError] = useState(null), [loading, setLoading] = useState(true);
  const load = useCallback(() => { setLoading(true); setError(null); api(path).then(setData).catch((e) => setError(e.message)).finally(() => setLoading(false)); }, [path]);
  useEffect(load, [load]);
  return { data, error, loading, reload: load };
}
