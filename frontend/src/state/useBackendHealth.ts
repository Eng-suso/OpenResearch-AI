import { useEffect, useState } from "react";

const HEALTH_CHECK_INTERVAL_MS = 60_000;

export function useBackendHealth() {
  const [status, setStatus] = useState<"connecting" | "online" | "offline">("connecting");

  useEffect(() => {
    const controller = new AbortController();
    let nextCheck: ReturnType<typeof setTimeout>;

    async function check() {
      try {
        const response = await fetch("/api/health", { signal: controller.signal, cache: "no-store" });
        if (!response.ok || (await response.json()).status !== "ok") {
          throw new Error("Backend health check failed");
        }
        if (!controller.signal.aborted) setStatus("online");
      } catch {
        if (!controller.signal.aborted) setStatus("offline");
      }
      if (!controller.signal.aborted) nextCheck = setTimeout(check, HEALTH_CHECK_INTERVAL_MS);
    }

    void check();
    return () => {
      controller.abort();
      clearTimeout(nextCheck);
    };
  }, []);

  return status;
}
