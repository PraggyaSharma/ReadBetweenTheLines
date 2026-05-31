"use client";

import { AnimatePresence, motion } from "framer-motion";
import type { ReactNode } from "react";

import type { StreamState, Telemetry } from "@/hooks/types";

function formatLabel(value: string): string {
  return value.replace(/_/g, " ");
}

function MetricBar({
  label,
  value,
  max = 10,
}: {
  label: string;
  value: number;
  max?: number;
}) {
  const percent = Math.min(100, Math.max(0, (value / max) * 100));

  return (
    <div className="space-y-1.5">
      <div className="flex items-center justify-between text-xs">
        <span className="font-medium text-zinc-600 dark:text-zinc-300">{label}</span>
        <span className="tabular-nums text-zinc-500 dark:text-zinc-400">
          {value}/{max}
        </span>
      </div>
      <div className="h-2 overflow-hidden rounded-full bg-zinc-200 dark:bg-zinc-800">
        <motion.div
          initial={{ width: 0 }}
          animate={{ width: `${percent}%` }}
          transition={{ duration: 0.45, ease: "easeOut" }}
          className="h-full rounded-full bg-brand-600 dark:bg-brand-500"
        />
      </div>
    </div>
  );
}

function Badge({ children }: { children: ReactNode }) {
  return (
    <span className="inline-flex items-center rounded-full bg-brand-50 px-3 py-1 text-xs font-medium capitalize text-brand-700 dark:bg-brand-950/60 dark:text-brand-300">
      {children}
    </span>
  );
}

function SkeletonBlock() {
  return (
    <div className="space-y-3">
      <div className="flex gap-2">
        <div className="h-7 w-24 animate-pulse rounded-full bg-zinc-200 dark:bg-zinc-800" />
        <div className="h-7 w-28 animate-pulse rounded-full bg-zinc-200 dark:bg-zinc-800" />
      </div>
      <div className="h-2 animate-pulse rounded-full bg-zinc-200 dark:bg-zinc-800" />
      <div className="h-2 animate-pulse rounded-full bg-zinc-200 dark:bg-zinc-800" />
      <div className="h-7 w-20 animate-pulse rounded-lg bg-zinc-200 dark:bg-zinc-800" />
    </div>
  );
}

interface TelemetryAccordionProps {
  telemetry: Telemetry | null;
  state: StreamState;
}

export function TelemetryAccordion({ telemetry, state }: TelemetryAccordionProps) {
  const isActive = state === "streaming" || state === "done" || state === "error";
  const showSkeleton = state === "streaming" && !telemetry;

  if (!isActive) {
    return null;
  }

  return (
    <motion.section
      initial={{ opacity: 0, height: 0 }}
      animate={{ opacity: 1, height: "auto" }}
      transition={{ duration: 0.25 }}
      className="overflow-hidden rounded-2xl border border-zinc-200 bg-white shadow-sm dark:border-zinc-700 dark:bg-zinc-900"
    >
      <details open className="group">
        <summary className="cursor-pointer list-none px-5 py-4 marker:content-none">
          <div className="flex items-center justify-between gap-3">
            <h2 className="text-sm font-semibold uppercase tracking-wide text-brand-600 dark:text-brand-400">
              Telemetry
            </h2>
            <span className="text-xs text-zinc-500 transition group-open:rotate-180 dark:text-zinc-400">
              ▾
            </span>
          </div>
        </summary>

        <div className="border-t border-zinc-100 px-5 pb-5 pt-4 dark:border-zinc-800">
          <AnimatePresence mode="wait">
            {showSkeleton ? (
              <motion.div
                key="skeleton"
                initial={{ opacity: 0 }}
                animate={{ opacity: 1 }}
                exit={{ opacity: 0 }}
              >
                <SkeletonBlock />
              </motion.div>
            ) : telemetry ? (
              <motion.div
                key="telemetry"
                initial={{ opacity: 0, y: 6 }}
                animate={{ opacity: 1, y: 0 }}
                exit={{ opacity: 0 }}
                className="grid gap-4 sm:grid-cols-2"
              >
                <div className="space-y-2">
                  <p className="text-xs font-medium uppercase tracking-wide text-zinc-500 dark:text-zinc-400">
                    Primary emotion
                  </p>
                  <Badge>{formatLabel(telemetry.primary_emotion)}</Badge>
                </div>

                <div className="space-y-2">
                  <p className="text-xs font-medium uppercase tracking-wide text-zinc-500 dark:text-zinc-400">
                    Underlying need
                  </p>
                  <Badge>{formatLabel(telemetry.underlying_need)}</Badge>
                </div>

                <MetricBar label="Urgency" value={telemetry.urgency} />
                <MetricBar
                  label="Passive aggression"
                  value={telemetry.passive_aggression_score}
                />

                <div className="space-y-1.5 sm:col-span-2">
                  <div className="flex items-center justify-between text-xs">
                    <span className="font-medium text-zinc-600 dark:text-zinc-300">
                      Confidence
                    </span>
                    <span className="tabular-nums text-zinc-500 dark:text-zinc-400">
                      {Math.round(telemetry.confidence * 100)}%
                    </span>
                  </div>
                  <div className="h-2 overflow-hidden rounded-full bg-zinc-200 dark:bg-zinc-800">
                    <motion.div
                      initial={{ width: 0 }}
                      animate={{ width: `${telemetry.confidence * 100}%` }}
                      transition={{ duration: 0.45, ease: "easeOut" }}
                      className="h-full rounded-full bg-emerald-600 dark:bg-emerald-500"
                    />
                  </div>
                </div>
              </motion.div>
            ) : null}
          </AnimatePresence>
        </div>
      </details>
    </motion.section>
  );
}
