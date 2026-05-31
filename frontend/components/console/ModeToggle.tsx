"use client";

import { motion } from "framer-motion";

import type { Mode } from "@/hooks/types";

const MODES: { id: Mode; label: string; description: string }[] = [
  {
    id: "subtext_lens",
    label: "Deep Read",
    description: "Surface implied meaning, tone, and what may be left unsaid.",
  },
  {
    id: "brevity_bridge",
    label: "Quick Read",
    description: "Expand short, direct messages into fuller intent and context.",
  },
];

interface ModeToggleProps {
  mode: Mode;
  onChange: (mode: Mode) => void;
  disabled?: boolean;
}

export function ModeToggle({ mode, onChange, disabled = false }: ModeToggleProps) {
  const active = MODES.find((item) => item.id === mode) ?? MODES[0];

  return (
    <div className="space-y-3">
      <div
        className="relative grid grid-cols-2 rounded-full border border-zinc-200 bg-zinc-100/80 p-1 dark:border-zinc-700 dark:bg-zinc-900/80"
        role="tablist"
        aria-label="Translation mode"
      >
        {MODES.map((item) => {
          const isActive = item.id === mode;
          return (
            <button
              key={item.id}
              type="button"
              role="tab"
              aria-selected={isActive}
              disabled={disabled}
              onClick={() => onChange(item.id)}
              className={`relative z-10 rounded-full px-4 py-2.5 text-sm font-medium transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand-500 focus-visible:ring-offset-2 disabled:cursor-not-allowed disabled:opacity-60 dark:focus-visible:ring-offset-zinc-950 ${
                isActive
                  ? "text-zinc-900 dark:text-zinc-50"
                  : "text-zinc-500 hover:text-zinc-700 dark:text-zinc-400 dark:hover:text-zinc-200"
              }`}
            >
              {isActive && (
                <motion.span
                  layoutId="mode-toggle-pill"
                  className="absolute inset-0 rounded-full bg-white shadow-sm dark:bg-zinc-800"
                  transition={{ type: "spring", stiffness: 420, damping: 34 }}
                />
              )}
              <span className="relative">{item.label}</span>
            </button>
          );
        })}
      </div>

      <motion.p
        key={active.id}
        initial={{ opacity: 0, y: 4 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.18 }}
        className="text-sm text-zinc-600 dark:text-zinc-400"
      >
        {active.description}
      </motion.p>
    </div>
  );
}
