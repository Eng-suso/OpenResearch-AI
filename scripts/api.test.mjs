import assert from "node:assert/strict";
import { test } from "node:test";

const base = process.env.OPENRESEARCH_TEST_URL ?? "http://127.0.0.1:5173";

async function call(path, expected, options) {
  const response = await fetch(new URL(path, base), options);
  console.log(`[${options?.method ?? "GET"}] ${path} -> ${response.status} (expected ${expected})`);
  assert.equal(response.status, expected);
  return response;
}

test("Vite proxy forwards GET status, SSE and report responses", async () => {
  await call("/api/health", 200);
  const session = await (await call("/api/sessions", 201, { method: "POST" })).json();
  const path = `/api/sessions/${session.id}`;
  try {
    assert.equal((await (await call(`${path}/status`, 200)).json()).status, "idle");
    const controller = new AbortController();
    const timeout = setTimeout(() => controller.abort(), 5000);
    try {
      const events = await call(`${path}/events`, 200, { signal: controller.signal });
      assert.match(events.headers.get("content-type"), /text\/event-stream/);
      const reader = events.body.pipeThrough(new TextDecoderStream()).getReader();
      let frame = "";
      while (!frame.includes("\n\n")) {
        const { value, done } = await reader.read();
        assert.equal(done, false);
        frame += value;
      }
      assert.match(frame, /event: status/);
      assert.match(frame, /"status":"idle"/);
    } finally {
      clearTimeout(timeout);
      controller.abort();
    }
    await call(`${path}/report`, 409);
    for (const endpoint of ["status", "events", "report"]) {
      await call(`/api/sessions/invalid/${endpoint}`, 422);
    }
  } finally {
    await call(path, 204, { method: "DELETE" });
  }
  for (const endpoint of ["status", "events", "report"]) {
    await call(`${path}/${endpoint}`, 404);
  }
});

