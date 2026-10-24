import { useCallback, useState } from "react";
import { useRouter } from "next/router";

export function useApi() {
  const [loading, setLoading] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);
  const router = useRouter();

  const request = useCallback(async (url: string, method: string = "GET", body: any = null) => {
    setLoading(true);
    setError(null);
    try {
      const endpoint = `/api${url}`; 
      
      const headers: Record<string, string> = { "Content-Type": "application/json" };

      const response = await fetch(endpoint, {
        method,
        headers,
        credentials: "same-origin",
        body: body ? JSON.stringify(body) : null,
      });

      // Auto-logout on 401: token expired or invalid
      if (response.status === 401) {
        void fetch("/api/auth/logout", { method: "POST", credentials: "same-origin" });
        router.replace("/login");
        throw new Error("Sesi Anda telah berakhir. Silakan login kembali.");
      }

      const data = await response.json();
      if (!response.ok) throw new Error(data.message || "Request failed");
      return data;
    } catch (err: any) {
      setError(err.message);
      throw err;
    } finally {
      setLoading(false);
    }
  }, [router]);

  const saveHistory = useCallback(async (session_id: string) => {
    return request("/history/save", "POST", { session_id });
  }, [request]);

  const getHistory = useCallback(async (session_id?: string) => {
      if(session_id) return request(`/history/${session_id}`, "GET");
      return request("/history/all", "GET");
  }, [request]);

  const deleteHistory = useCallback(async (session_id: string) => {
      return request(`/history/delete?id=${session_id}`, "DELETE");
  }, [request]);

  const deleteAllHistory = useCallback(async () => {
      return request("/history/all", "DELETE");
  }, [request]);

  const getAnalyticsSummary = useCallback(async (experienceLevel?: string) => {
      const query = experienceLevel ? `?experience_level=${encodeURIComponent(experienceLevel)}` : "";
      return request(`/analytics/summary${query}`, "GET");
  }, [request]);

  const getAnalyticsTrend = useCallback(async (limit: number = 10, experienceLevel?: string) => {
      const levelQuery = experienceLevel ? `&experience_level=${encodeURIComponent(experienceLevel)}` : "";
      return request(`/analytics/trend?limit=${limit}${levelQuery}`, "GET");
  }, [request]);

  return { 
      loading, 
      error, 
      request, 
      saveHistory, 
      getHistory, 
      deleteHistory,
      deleteAllHistory,
      getAnalyticsSummary,
      getAnalyticsTrend
  };
}
