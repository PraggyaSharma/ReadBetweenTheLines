"use client";

import { useCallback, useState } from "react";

import { apiFetch } from "@/lib/api-fetch";

import type { HistoryItem, Mode, Telemetry } from "@/hooks/types";

export interface HistoryListResponse {
  items: HistoryItem[];
  limit: number;
}

interface UseHistoryResult {
  items: HistoryItem[];
  loading: boolean;
  error: string | null;
  loadHistory: (limit?: number) => Promise<void>;
}

export function useHistory(): UseHistoryResult {
  const [items, setItems] = useState<HistoryItem[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadHistory = useCallback(async (limit = 20) => {
    setLoading(true);
    setError(null);

    try {
      const response = await apiFetch(`/api/history?limit=${limit}`, {
        cache: "no-store",
      });

      if (response.status === 401) {
        throw new Error("Unable to load translation history.");
      }

      if (!response.ok) {
        throw new Error("Unable to load translation history.");
      }

      const data = (await response.json()) as HistoryListResponse;
      setItems(data.items);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to load history.");
    } finally {
      setLoading(false);
    }
  }, []);

  return {
    items,
    loading,
    error,
    loadHistory,
  };
}

export interface HistorySnapshot {
  mode: Mode;
  input: string;
  translation: string;
  telemetry: Telemetry | null;
}

export function historyItemToSnapshot(item: HistoryItem): HistorySnapshot {
  return {
    mode: item.mode,
    input: item.input_text,
    translation: item.output_text ?? "",
    telemetry: item.telemetry,
  };
}
