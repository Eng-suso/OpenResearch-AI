import { useEffect, useState } from "react";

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
      if (!controller.signal.aborted) nextCheck = setTimeout(check, 5000);
    }

    void check();
    return () => {
      controller.abort();
      clearTimeout(nextCheck);
    };
  }, []);

  return status;
}
