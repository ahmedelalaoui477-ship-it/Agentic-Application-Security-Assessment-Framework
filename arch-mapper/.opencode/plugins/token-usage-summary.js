import { mkdirSync, readFileSync, renameSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join } from "node:path";

const PLUGIN_ID = "token-usage-summary";
const EVENT_TYPES = [
  "session.usage.updated",
  "session.idle",
  "session.execution.succeeded",
  "session.execution.failed",
  "session.execution.interrupted",
];

function stateDirectory() {
  const configured = process.env.OPENCODE_USAGE_SUMMARY_STATE_DIR;
  if (typeof configured === "string" && configured.trim()) {
    return configured.trim();
  }
  const uid = typeof process.getuid === "function" ? process.getuid() : "user";
  return join(tmpdir(), `opencode-token-usage-summary-${uid}`);
}

function sessionFile(sessionID) {
  return join(
    stateDirectory(),
    "sessions",
    `${encodeURIComponent(sessionID)}.json`,
  );
}

function readState(file) {
  try {
    const parsed = JSON.parse(readFileSync(file, "utf8"));
    return parsed && typeof parsed === "object" && !Array.isArray(parsed)
      ? parsed
      : {};
  } catch {
    return {};
  }
}

function writeState(sessionID, mutate) {
  const file = sessionFile(sessionID);
  const state = readState(file);
  const next = {
    ...state,
    ...mutate(state),
    sessionID,
    updatedAt: Date.now(),
  };
  mkdirSync(dirname(file), { recursive: true });
  const temporary = `${file}.${process.pid}.${Math.random().toString(16).slice(2)}.tmp`;
  writeFileSync(temporary, JSON.stringify(next, null, 2), "utf8");
  renameSync(temporary, file);
}

function handleEvent(event) {
  const data = event?.data;
  const sessionID = data?.sessionID;
  if (typeof sessionID !== "string" || !sessionID) return;

  switch (event.type) {
    case "session.usage.updated":
      writeState(sessionID, () => ({
        usage: {
          cost: data.cost,
          tokens: data.tokens,
        },
      }));
      break;

    case "session.execution.succeeded":
      writeState(sessionID, () => ({
        completion: {
          status: "succeeded",
          event: event.type,
          at: Date.now(),
        },
      }));
      break;

    case "session.execution.failed":
      writeState(sessionID, () => ({
        completion: {
          status: "failed",
          event: event.type,
          at: Date.now(),
          error: data.error,
        },
      }));
      break;

    case "session.execution.interrupted":
      writeState(sessionID, () => ({
        completion: {
          status: "interrupted",
          event: event.type,
          at: Date.now(),
          reason: data.reason,
        },
      }));
      break;

    case "session.idle":
      writeState(sessionID, (state) => ({
        idle: { at: Date.now() },
        completion:
          state.completion ??
          {
            status: "idle",
            event: event.type,
            at: Date.now(),
          },
      }));
      break;
  }
}

export default {
  id: PLUGIN_ID,
  async setup(ctx) {
    const abort = new AbortController();
    const loop = (async () => {
      try {
        for await (const event of ctx.event.subscribe({
          types: EVENT_TYPES,
          signal: abort.signal,
        })) {
          try {
            handleEvent(event);
          } catch (error) {
            console.error(`${PLUGIN_ID}: failed to record event`, error);
          }
        }
      } catch (error) {
        if (!abort.signal.aborted) {
          console.error(`${PLUGIN_ID}: event stream failed`, error);
        }
      }
    })();

    return async () => {
      abort.abort();
      try {
        await loop;
      } catch {
        // The loop already reports unexpected failures.
      }
    };
  },
};
