// Prints the live /api/telemetry payload by running the site's own Pages Function locally.
// Used by publish_resumes.py --telemetry to refresh telemetry_snapshot.json.
import { readFile } from "node:fs/promises";
import { setDefaultResultOrder } from "node:dns";

setDefaultResultOrder("ipv4first");
globalThis.caches = { default: { match: async () => undefined, put: async () => {} } };

const source = await readFile(new URL("./functions/api/telemetry.js", import.meta.url), "utf8");
const { onRequestGet } = await import("data:text/javascript;base64," + Buffer.from(source).toString("base64"));
const response = await onRequestGet({
  request: new Request("https://alexander-sorrell-resume.pages.dev/api/telemetry?fresh=1"),
  waitUntil: () => {},
});
console.log(await response.text());
