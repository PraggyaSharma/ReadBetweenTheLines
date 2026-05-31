"use client";

import { motion } from "framer-motion";

import type { StreamState } from "@/hooks/types";

interface TranslationStreamProps {
  translation: string;
  state: StreamState;
}

export function TranslationStream({ translation, state }: TranslationStreamProps) {
  const isStreaming = state === "streaming";
  const isVisible = state !== "idle" || translation.length > 0;

  if (!isVisible) {
    return null;
  }

  return (
    <motion.section
      initial={{ opacity: 0, y: 8 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.22 }}
      className="rounded-2xl border border-zinc-200 bg-white p-5 shadow-sm dark:border-zinc-700 dark:bg-zinc-900"
      aria-live="polite"
      aria-busy={isStreaming}
    >
      <h2 className="mb-3 text-sm font-semibold uppercase tracking-wide text-brand-600 dark:text-brand-400">
        Translation
      </h2>

      {translation ? (
        <p className="whitespace-pre-wrap text-base leading-7 text-zinc-800 dark:text-zinc-100">
          {translation}
          {isStreaming && (
            <span
              aria-hidden
              className="ml-0.5 inline-block h-[1.1em] w-[2px] translate-y-[2px] animate-pulse bg-brand-600 dark:bg-brand-400"
            />
          )}
        </p>
      ) : (
        <p className="text-sm text-zinc-500 dark:text-zinc-400">
          Waiting for translation stream…
        </p>
      )}
    </motion.section>
  );
}
