import type {
  DoneEvent,
  ErrorEvent,
  Telemetry,
  TokenEvent,
  TranslateSSEEvent,
} from "@/hooks/types";

export type ParsedSSEEvent =
  | TranslateSSEEvent
  | { type: "unknown"; event: string; data: unknown };

const SSE_EVENT_NAMES = new Set(["telemetry", "token", "done", "error"]);

function isKnownEventName(value: string): value is TranslateSSEEvent["type"] {
  return SSE_EVENT_NAMES.has(value);
}

function parseEventBlock(block: string): Omit<ParsedSSEEvent, "type"> & { eventName: string } | null {
  const lines = block.split("\n");
  let eventName = "message";
  const dataLines: string[] = [];

  for (const line of lines) {
    if (line.startsWith("event:")) {
      eventName = line.slice(6).trim();
      continue;
    }

    if (line.startsWith("data:")) {
      dataLines.push(line.slice(5).trimStart());
    }
  }

  if (dataLines.length === 0) {
    return null;
  }

  const rawData = dataLines.join("\n");

  try {
    return {
      eventName,
      data: JSON.parse(rawData) as unknown,
    };
  } catch {
    return {
      eventName,
      data: rawData,
    };
  }
}

export function toTranslateSSEEvent(
  eventName: string,
  data: unknown,
): ParsedSSEEvent | null {
  if (!isKnownEventName(eventName)) {
    if (eventName === "message") {
      return null;
    }
    return { type: "unknown", event: eventName, data };
  }

  switch (eventName) {
    case "telemetry":
      return { type: "telemetry", data: data as Telemetry };
    case "token":
      return { type: "token", data: data as TokenEvent };
    case "done":
      return { type: "done", data: data as DoneEvent };
    case "error":
      return { type: "error", data: data as ErrorEvent };
    default:
      return null;
  }
}

/**
 * Split an SSE text buffer into complete event blocks and a trailing remainder.
 * Handles TCP fragmentation by keeping partial blocks in `remainder`.
 */
export function parseSSEBuffer(buffer: string): {
  events: ParsedSSEEvent[];
  remainder: string;
} {
  const normalized = buffer.replace(/\r\n/g, "\n");
  const blocks = normalized.split("\n\n");
  const remainder = blocks.pop() ?? "";
  const events: ParsedSSEEvent[] = [];

  for (const block of blocks) {
    const trimmed = block.trim();
    if (!trimmed || trimmed.startsWith(":")) {
      continue;
    }

    const parsed = parseEventBlock(trimmed);
    if (!parsed) {
      continue;
    }

    const event = toTranslateSSEEvent(parsed.eventName, parsed.data);
    if (event) {
      events.push(event);
    }
  }

  return { events, remainder };
}

/**
 * Incrementally parse SSE chunks from a ReadableStream.
 */
export async function* readSSEStream(
  stream: ReadableStream<Uint8Array>,
  signal?: AbortSignal,
): AsyncGenerator<ParsedSSEEvent> {
  const reader = stream.getReader();
  const decoder = new TextDecoder();
  let buffer = "";

  try {
    while (true) {
      if (signal?.aborted) {
        throw new DOMException("Aborted", "AbortError");
      }

      const { done, value } = await reader.read();
      if (done) {
        break;
      }

      buffer += decoder.decode(value, { stream: true });
      const { events, remainder } = parseSSEBuffer(buffer);
      buffer = remainder;

      for (const event of events) {
        yield event;
      }
    }

    if (buffer.trim()) {
      const { events } = parseSSEBuffer(`${buffer}\n\n`);
      for (const event of events) {
        yield event;
      }
    }
  } finally {
    reader.releaseLock();
  }
}
