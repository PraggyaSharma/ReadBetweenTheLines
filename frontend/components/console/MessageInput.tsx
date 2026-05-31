"use client";

import type { Mode } from "@/hooks/types";

const MAX_CHARS = 2000;

const PLACEHOLDERS: Record<Mode, string> = {
  subtext_lens:
    'e.g. "Sure, do whatever you want." — paste the message that felt layered or indirect.',
  brevity_bridge:
    'e.g. "k" or "fine." — paste the short reply you want expanded into clear intent.',
};

interface MessageInputProps {
  value: string;
  mode: Mode;
  onChange: (value: string) => void;
  disabled?: boolean;
}

export function MessageInput({
  value,
  mode,
  onChange,
  disabled = false,
}: MessageInputProps) {
  const charCount = value.length;
  const overLimit = charCount > MAX_CHARS;

  return (
    <div className="space-y-2">
      <label htmlFor="message-input" className="text-sm font-medium text-zinc-800 dark:text-zinc-200">
        Message to analyze
      </label>
      <textarea
        id="message-input"
        value={value}
        onChange={(event) => onChange(event.target.value)}
        disabled={disabled}
        rows={6}
        maxLength={MAX_CHARS + 50}
        placeholder={PLACEHOLDERS[mode]}
        className="w-full resize-y rounded-2xl border border-zinc-200 bg-white px-4 py-3 text-sm leading-6 text-zinc-900 shadow-sm transition placeholder:text-zinc-400 focus:border-brand-500 focus:outline-none focus:ring-2 focus:ring-brand-500/20 disabled:cursor-not-allowed disabled:opacity-60 dark:border-zinc-700 dark:bg-zinc-900 dark:text-zinc-100 dark:placeholder:text-zinc-500"
      />
      <div className="flex items-center justify-between text-xs">
        <span className="text-zinc-500 dark:text-zinc-400">
          Modes reflect communication style, not gender.
        </span>
        <span
          className={
            overLimit
              ? "font-medium text-red-600 dark:text-red-400"
              : "text-zinc-500 dark:text-zinc-400"
          }
        >
          {charCount}/{MAX_CHARS}
        </span>
      </div>
    </div>
  );
}

export { MAX_CHARS };
