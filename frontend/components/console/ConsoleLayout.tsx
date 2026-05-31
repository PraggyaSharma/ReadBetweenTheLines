"use client";

import { useCallback, useEffect, useRef, useState } from "react";

import { AnalyzeButton } from "@/components/console/AnalyzeButton";
import { MAX_CHARS, MessageInput } from "@/components/console/MessageInput";
import { ModeToggle } from "@/components/console/ModeToggle";
import { TelemetryAccordion } from "@/components/console/TelemetryAccordion";
import { TranslationStream } from "@/components/console/TranslationStream";
import type { HistorySnapshot } from "@/hooks/useHistory";
import { useTranslateStream } from "@/hooks/useTranslateStream";
import type { Mode } from "@/hooks/types";
import { Button } from "@/components/ui/button";

interface ConsoleLayoutProps {
  historySnapshot?: HistorySnapshot | null;
  onClearHistorySnapshot?: () => void;
  onTranslationDone?: () => void;
}

export function ConsoleLayout({
  historySnapshot = null,
  onClearHistorySnapshot,
  onTranslationDone,
}: ConsoleLayoutProps) {
  const [mode, setMode] = useState<Mode>("subtext_lens");
  const [input, setInput] = useState("");
  const { state, telemetry, translation, error, analyze, reset } = useTranslateStream();
  const previousStateRef = useRef(state);

  const isHistoryView = historySnapshot !== null;
  const displayMode = isHistoryView ? historySnapshot.mode : mode;
  const displayInput = isHistoryView ? historySnapshot.input : input;
  const displayTelemetry = isHistoryView ? historySnapshot.telemetry : telemetry;
  const displayTranslation = isHistoryView ? historySnapshot.translation : translation;
  const displayState = isHistoryView ? "done" : state;

  const trimmed = input.trim();
  const isOverLimit = input.length > MAX_CHARS;
  const isStreaming = state === "streaming";
  const canSubmit = trimmed.length > 0 && !isOverLimit && !isStreaming && !isHistoryView;

  useEffect(() => {
    if (previousStateRef.current !== "done" && state === "done" && !isHistoryView) {
      onTranslationDone?.();
    }
    previousStateRef.current = state;
  }, [isHistoryView, onTranslationDone, state]);

  const handleSubmit = useCallback(async () => {
    if (isHistoryView) {
      return;
    }
    if (isStreaming || !trimmed || isOverLimit) {
      return;
    }
    onClearHistorySnapshot?.();
    await analyze(trimmed, mode);
  }, [
    analyze,
    isHistoryView,
    isOverLimit,
    isStreaming,
    mode,
    onClearHistorySnapshot,
    trimmed,
  ]);

  const handleModeChange = useCallback(
    (nextMode: Mode) => {
      if (isHistoryView) {
        return;
      }
      setMode(nextMode);
      if (state !== "idle") {
        reset();
      }
      onClearHistorySnapshot?.();
    },
    [isHistoryView, onClearHistorySnapshot, reset, state],
  );

  const handleInputChange = useCallback(
    (value: string) => {
      if (isHistoryView) {
        return;
      }
      setInput(value);
      onClearHistorySnapshot?.();
    },
    [isHistoryView, onClearHistorySnapshot],
  );

  return (
    <main className="mx-auto flex w-full max-w-3xl flex-1 flex-col gap-6 px-4 py-8 sm:px-6 sm:py-10">
      <header className="space-y-2">
        <p className="text-sm font-medium uppercase tracking-widest text-brand-600 dark:text-brand-400">
          Translate console
        </p>
        <h1 className="text-3xl font-bold tracking-tight text-brand-700 dark:text-brand-400">
          Decode the message
        </h1>
        <p className="text-sm text-zinc-600 dark:text-zinc-400">
          Paste a message, pick a mode, and stream a live analysis from the API.
        </p>
      </header>

      {isHistoryView && (
        <div className="flex flex-col gap-3 rounded-2xl border border-brand-200 bg-brand-50/70 px-4 py-3 sm:flex-row sm:items-center sm:justify-between dark:border-brand-900/60 dark:bg-brand-950/30">
          <p className="text-sm text-brand-800 dark:text-brand-200">
            Viewing a past translation — read-only snapshot from history.
          </p>
          <Button type="button" variant="outline" size="sm" onClick={onClearHistorySnapshot}>
            Back to editor
          </Button>
        </div>
      )}

      <ModeToggle
        mode={displayMode}
        onChange={handleModeChange}
        disabled={isStreaming || isHistoryView}
      />

      <MessageInput
        value={displayInput}
        mode={displayMode}
        onChange={handleInputChange}
        disabled={isStreaming || isHistoryView}
      />

      {!isHistoryView && error && (
        <div
          role="alert"
          className="rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-800 dark:border-red-900/60 dark:bg-red-950/40 dark:text-red-200"
        >
          {error}
        </div>
      )}

      {!isHistoryView && (
        <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
          <AnalyzeButton
            state={state}
            disabled={!canSubmit && state !== "done"}
            onClick={handleSubmit}
          />
          {state === "done" && (
            <p className="text-xs text-zinc-500 dark:text-zinc-400">
              Analysis complete — edit the message or switch modes to run again.
            </p>
          )}
        </div>
      )}

      <TelemetryAccordion telemetry={displayTelemetry} state={displayState} />
      <TranslationStream translation={displayTranslation} state={displayState} />
    </main>
  );
}
