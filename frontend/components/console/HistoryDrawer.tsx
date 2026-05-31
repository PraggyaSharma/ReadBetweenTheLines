"use client";

import { AnimatePresence, motion } from "framer-motion";
import { useEffect } from "react";

import type { HistoryItem } from "@/hooks/types";
import { useHistory } from "@/hooks/useHistory";

const INPUT_PREVIEW_LENGTH = 80;

function formatRelativeTime(iso: string): string {
  const diffMs = Date.now() - new Date(iso).getTime();
  const seconds = Math.floor(diffMs / 1000);

  if (seconds < 60) {
    return "just now";
  }

  const minutes = Math.floor(seconds / 60);
  if (minutes < 60) {
    return `${minutes} minute${minutes === 1 ? "" : "s"} ago`;
  }

  const hours = Math.floor(minutes / 60);
  if (hours < 24) {
    return `${hours} hour${hours === 1 ? "" : "s"} ago`;
  }

  const days = Math.floor(hours / 24);
  if (days < 7) {
    return `${days} day${days === 1 ? "" : "s"} ago`;
  }

  return new Date(iso).toLocaleDateString();
}

function truncateInput(text: string): string {
  if (text.length <= INPUT_PREVIEW_LENGTH) {
    return text;
  }
  return `${text.slice(0, INPUT_PREVIEW_LENGTH).trimEnd()}…`;
}

function formatMode(mode: HistoryItem["mode"]): string {
  return mode === "subtext_lens" ? "Deep Read" : "Quick Read";
}

interface HistoryDrawerProps {
  open: boolean;
  onClose: () => void;
  onSelect: (item: HistoryItem) => void;
  refreshToken?: number;
}

export function HistoryDrawer({
  open,
  onClose,
  onSelect,
  refreshToken = 0,
}: HistoryDrawerProps) {
  const { items, loading, error, loadHistory } = useHistory();

  useEffect(() => {
    if (open) {
      void loadHistory();
    }
  }, [loadHistory, open, refreshToken]);

  useEffect(() => {
    if (!open) {
      return;
    }

    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key === "Escape") {
        onClose();
      }
    };

    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [onClose, open]);

  return (
    <AnimatePresence>
      {open && (
        <>
          <motion.button
            type="button"
            aria-label="Close history drawer"
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            transition={{ duration: 0.18 }}
            className="fixed inset-0 z-40 bg-zinc-950/40 backdrop-blur-[1px]"
            onClick={onClose}
          />

          <motion.aside
            initial={{ x: "-100%" }}
            animate={{ x: 0 }}
            exit={{ x: "-100%" }}
            transition={{ type: "spring", stiffness: 360, damping: 36 }}
            className="fixed inset-y-0 left-0 z-50 flex w-full max-w-md flex-col border-r border-zinc-200 bg-white shadow-2xl dark:border-zinc-800 dark:bg-zinc-950"
            role="dialog"
            aria-modal="true"
            aria-labelledby="history-drawer-title"
          >
            <div className="flex items-center justify-between border-b border-zinc-200 px-5 py-4 dark:border-zinc-800">
              <div>
                <p className="text-xs font-semibold uppercase tracking-wide text-brand-600 dark:text-brand-400">
                  Archive
                </p>
                <h2
                  id="history-drawer-title"
                  className="text-lg font-semibold text-zinc-900 dark:text-zinc-50"
                >
                  History
                </h2>
              </div>
              <button
                type="button"
                onClick={onClose}
                className="rounded-full px-3 py-1 text-sm text-zinc-500 transition hover:bg-zinc-100 hover:text-zinc-800 dark:hover:bg-zinc-900 dark:hover:text-zinc-200"
              >
                Close
              </button>
            </div>

            <div className="flex-1 overflow-y-auto px-5 py-4">
              {loading && (
                <div className="space-y-3">
                  {[0, 1, 2].map((index) => (
                    <div
                      key={index}
                      className="h-20 animate-pulse rounded-2xl bg-zinc-200 dark:bg-zinc-800"
                    />
                  ))}
                </div>
              )}

              {error && (
                <div
                  role="alert"
                  className="rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-800 dark:border-red-900/60 dark:bg-red-950/40 dark:text-red-200"
                >
                  {error}
                </div>
              )}

              {!loading && !error && items.length === 0 && (
                <p className="text-sm text-zinc-500 dark:text-zinc-400">
                  No translations yet. Analyze a message to build your history.
                </p>
              )}

              {!loading && items.length > 0 && (
                <ul className="space-y-3">
                  {items.map((item) => (
                    <li key={item.id}>
                      <button
                        type="button"
                        onClick={() => {
                          onSelect(item);
                          onClose();
                        }}
                        className="w-full rounded-2xl border border-zinc-200 bg-zinc-50/80 px-4 py-3 text-left transition hover:border-brand-300 hover:bg-brand-50/50 dark:border-zinc-800 dark:bg-zinc-900/60 dark:hover:border-brand-700 dark:hover:bg-brand-950/30"
                      >
                        <div className="mb-2 flex items-center justify-between gap-2">
                          <span className="text-xs font-medium uppercase tracking-wide text-brand-600 dark:text-brand-400">
                            {formatMode(item.mode)}
                          </span>
                          <span className="text-xs text-zinc-500 dark:text-zinc-400">
                            {formatRelativeTime(item.created_at)}
                          </span>
                        </div>
                        <p className="text-sm leading-6 text-zinc-800 dark:text-zinc-100">
                          {truncateInput(item.input_text)}
                        </p>
                        {item.safety_flag && (
                          <p className="mt-2 text-xs font-medium text-amber-700 dark:text-amber-300">
                            Safety-flagged — not indexed for retrieval
                          </p>
                        )}
                      </button>
                    </li>
                  ))}
                </ul>
              )}
            </div>
          </motion.aside>
        </>
      )}
    </AnimatePresence>
  );
}
