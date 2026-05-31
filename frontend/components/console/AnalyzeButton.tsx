"use client";

import { Button } from "@/components/ui/button";
import type { StreamState } from "@/hooks/types";

interface AnalyzeButtonProps {
  state: StreamState;
  disabled: boolean;
  onClick: () => void;
}

export function AnalyzeButton({ state, disabled, onClick }: AnalyzeButtonProps) {
  const isAnalyzing = state === "streaming";
  const label =
    state === "done" ? "Analyze again" : isAnalyzing ? "Analyzing…" : "Analyze message";

  return (
    <Button
      type="button"
      size="lg"
      disabled={disabled || isAnalyzing}
      onClick={onClick}
      className="w-full sm:w-auto"
    >
      {isAnalyzing && (
        <span
          aria-hidden
          className="mr-2 inline-block h-4 w-4 animate-spin rounded-full border-2 border-white/30 border-t-white"
        />
      )}
      {label}
    </Button>
  );
}
