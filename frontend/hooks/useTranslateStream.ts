"use client";

import { useCallback, useEffect, useRef, useState } from "react";

import type { Mode, StreamState, Telemetry, UseTranslateStream } from "@/hooks/types";
import { RateLimitError, streamTranslate } from "@/lib/api-client";
import { readSSEStream } from "@/lib/sse-parser";

export function useTranslateStream(): UseTranslateStream {
  const [state, setState] = useState<StreamState>("idle");
  const [telemetry, setTelemetry] = useState<Telemetry | null>(null);
  const [translation, setTranslation] = useState("");
  const [error, setError] = useState<string | null>(null);
  const abortRef = useRef<AbortController | null>(null);

  const reset = useCallback(() => {
    abortRef.current?.abort();
    abortRef.current = null;
    setState("idle");
    setTelemetry(null);
    setTranslation("");
    setError(null);
  }, []);

  useEffect(() => {
    return () => {
      abortRef.current?.abort();
    };
  }, []);

  const analyze = useCallback(async (input: string, mode: Mode) => {
    abortRef.current?.abort();
    const controller = new AbortController();
    abortRef.current = controller;
    const { signal } = controller;

    setState("streaming");
    setTelemetry(null);
    setTranslation("");
    setError(null);

    try {
      const response = await streamTranslate(
        { input_text: input.trim(), mode },
        { signal },
      );

      if (!response.body) {
        throw new Error("No stream received from server.");
      }

      let finished = false;

      for await (const event of readSSEStream(response.body, signal)) {
        if (signal.aborted) {
          return;
        }

        switch (event.type) {
          case "telemetry":
            setTelemetry(event.data);
            break;
          case "token":
            setTranslation((prev) => prev + event.data.delta);
            break;
          case "done":
            finished = true;
            setState("done");
            break;
          case "error":
            setState("error");
            setError(event.data.message);
            return;
          case "unknown":
            break;
        }
      }

      if (!signal.aborted && !finished) {
        setState("done");
      }
    } catch (err) {
      if (err instanceof DOMException && err.name === "AbortError") {
        return;
      }

      setState("error");

      if (err instanceof RateLimitError) {
        setError(
          `${err.message} Try again in ${Math.ceil(err.retryAfter)} second${err.retryAfter === 1 ? "" : "s"}.`,
        );
        return;
      }

      setError(err instanceof Error ? err.message : "Something went wrong.");
    } finally {
      if (abortRef.current === controller) {
        abortRef.current = null;
      }
    }
  }, []);

  return {
    state,
    telemetry,
    translation,
    error,
    analyze,
    reset,
  };
}
