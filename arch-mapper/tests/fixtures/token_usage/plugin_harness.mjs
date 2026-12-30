import { readFile, writeFile } from "node:fs/promises";
import path from "node:path";
import { pathToFileURL } from "node:url";

const [pluginModule, eventsPath, stateDir] = process.argv.slice(2);
if (!pluginModule || !eventsPath || !stateDir) {
  console.error("usage: plugin_harness.mjs <plugin> <events> <state-dir>");
  process.exit(2);
}

process.env.OPENCODE_USAGE_SUMMARY_STATE_DIR = stateDir;
const events = JSON.parse(await readFile(eventsPath, "utf8"));
const plugin = (await import(pathToFileURL(pluginModule).href)).default;

let aborted = false;
const ctx = {
  event: {
    subscribe(options) {
      return {
        async *[Symbol.asyncIterator]() {
          for (const event of events) yield event;
          await new Promise((resolve) => {
            if (options.signal?.aborted) {
              resolve();
              return;
            }
            options.signal?.addEventListener("abort", resolve, { once: true });
          });
          aborted = true;
        },
      };
    },
  },
};

const cleanup = await plugin.setup(ctx);
if (typeof cleanup !== "function") {
  throw new Error("plugin setup did not return a cleanup function");
}
await new Promise((resolve) => setTimeout(resolve, 100));
await cleanup();

await writeFile(
  path.join(stateDir, "harness.json"),
  JSON.stringify({ id: plugin.id, aborted }),
  "utf8",
);
console.log(JSON.stringify({ id: plugin.id, aborted }));
