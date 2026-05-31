"use client";

import { useCallback, useState } from "react";

import { apiFetch } from "@/lib/api-fetch";

export const MAX_PROFILE_NOTES = 5000;

export interface Profile {
  context_notes: string | null;
  updated_at: string | null;
}

export interface Me {
  user_id: string;
  email: string;
  created_at: string;
}

interface UseProfileResult {
  profile: Profile | null;
  notes: string;
  setNotes: (value: string) => void;
  loading: boolean;
  saving: boolean;
  error: string | null;
  successMessage: string | null;
  loadProfile: () => Promise<void>;
  saveProfile: () => Promise<boolean>;
  clearSuccess: () => void;
}

export function useProfile(): UseProfileResult {
  const [profile, setProfile] = useState<Profile | null>(null);
  const [notes, setNotes] = useState("");
  const [loading, setLoading] = useState(false);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [successMessage, setSuccessMessage] = useState<string | null>(null);

  const clearSuccess = useCallback(() => {
    setSuccessMessage(null);
  }, []);

  const loadProfile = useCallback(async () => {
    setLoading(true);
    setError(null);

    try {
      const response = await apiFetch("/api/profile", { cache: "no-store" });

      if (response.status === 401) {
        throw new Error("Unable to load relationship context.");
      }

      if (!response.ok) {
        throw new Error("Unable to load relationship context.");
      }

      const data = (await response.json()) as Profile;
      setProfile(data);
      setNotes(data.context_notes ?? "");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to load profile.");
    } finally {
      setLoading(false);
    }
  }, []);

  const saveProfile = useCallback(async (): Promise<boolean> => {
    if (notes.length > MAX_PROFILE_NOTES) {
      setError(`Notes must be ${MAX_PROFILE_NOTES} characters or fewer.`);
      return false;
    }

    setSaving(true);
    setError(null);
    setSuccessMessage(null);

    try {
      const response = await apiFetch("/api/profile", {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ context_notes: notes }),
      });

      if (response.status === 401) {
        throw new Error("Unable to save relationship context.");
      }

      if (!response.ok) {
        let message = "Unable to save relationship context.";
        try {
          const payload = (await response.json()) as { message?: string };
          if (payload.message) {
            message = payload.message;
          }
        } catch {
          // ignore
        }
        throw new Error(message);
      }

      const data = (await response.json()) as Profile;
      setProfile(data);
      setNotes(data.context_notes ?? "");
      setSuccessMessage("Relationship context saved.");
      return true;
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to save profile.");
      return false;
    } finally {
      setSaving(false);
    }
  }, [notes]);

  return {
    profile,
    notes,
    setNotes,
    loading,
    saving,
    error,
    successMessage,
    loadProfile,
    saveProfile,
    clearSuccess,
  };
}

export async function fetchMe(): Promise<Me> {
  const response = await apiFetch("/api/me", { cache: "no-store" });

  if (!response.ok) {
    throw new Error("Unable to load account info.");
  }

  return (await response.json()) as Me;
}
