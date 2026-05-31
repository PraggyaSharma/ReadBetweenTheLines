"use client";

import { AnimatePresence, motion } from "framer-motion";
import { useEffect } from "react";

import { Button } from "@/components/ui/button";
import { MAX_PROFILE_NOTES, useProfile } from "@/hooks/useProfile";

interface ProfilePanelProps {
  open: boolean;
  onClose: () => void;
}

export function ProfilePanel({ open, onClose }: ProfilePanelProps) {
  const {
    notes,
    setNotes,
    loading,
    saving,
    error,
    successMessage,
    loadProfile,
    saveProfile,
    clearSuccess,
  } = useProfile();

  useEffect(() => {
    if (open) {
      void loadProfile();
    }
  }, [loadProfile, open]);

  useEffect(() => {
    if (!successMessage) {
      return;
    }

    const timer = window.setTimeout(() => {
      clearSuccess();
    }, 3000);

    return () => window.clearTimeout(timer);
  }, [clearSuccess, successMessage]);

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

  const overLimit = notes.length > MAX_PROFILE_NOTES;
  const canSave = !saving && !loading && !overLimit;

  return (
    <>
      <AnimatePresence>
        {open && (
          <>
            <motion.button
              type="button"
              aria-label="Close relationship context panel"
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              exit={{ opacity: 0 }}
              transition={{ duration: 0.18 }}
              className="fixed inset-0 z-40 bg-zinc-950/40 backdrop-blur-[1px]"
              onClick={onClose}
            />

            <motion.aside
              initial={{ x: "100%" }}
              animate={{ x: 0 }}
              exit={{ x: "100%" }}
              transition={{ type: "spring", stiffness: 360, damping: 36 }}
              className="fixed inset-y-0 right-0 z-50 flex w-full max-w-md flex-col border-l border-zinc-200 bg-white shadow-2xl dark:border-zinc-800 dark:bg-zinc-950"
              role="dialog"
              aria-modal="true"
              aria-labelledby="profile-panel-title"
            >
              <div className="flex items-center justify-between border-b border-zinc-200 px-5 py-4 dark:border-zinc-800">
                <div>
                  <p className="text-xs font-semibold uppercase tracking-wide text-brand-600 dark:text-brand-400">
                    Profile
                  </p>
                  <h2
                    id="profile-panel-title"
                    className="text-lg font-semibold text-zinc-900 dark:text-zinc-50"
                  >
                    Relationship Context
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

              <div className="flex flex-1 flex-col gap-4 overflow-y-auto px-5 py-5">
                <p className="text-sm text-zinc-600 dark:text-zinc-400">
                  Optional notes that help personalize analysis (e.g., partner works night
                  shifts).
                </p>

                <div className="space-y-2">
                  <label
                    htmlFor="profile-notes"
                    className="text-sm font-medium text-zinc-800 dark:text-zinc-200"
                  >
                    Context notes
                  </label>
                  <textarea
                    id="profile-notes"
                    value={notes}
                    onChange={(event) => setNotes(event.target.value)}
                    disabled={loading || saving}
                    rows={10}
                    placeholder="We communicate mostly by text after 10pm. They tend to be brief when stressed."
                    className="w-full resize-y rounded-2xl border border-zinc-200 bg-white px-4 py-3 text-sm leading-6 text-zinc-900 shadow-sm transition placeholder:text-zinc-400 focus:border-brand-500 focus:outline-none focus:ring-2 focus:ring-brand-500/20 disabled:cursor-not-allowed disabled:opacity-60 dark:border-zinc-700 dark:bg-zinc-900 dark:text-zinc-100 dark:placeholder:text-zinc-500"
                  />
                  <div className="flex items-center justify-between text-xs">
                    <span className="text-zinc-500 dark:text-zinc-400">
                      Stored securely and used only for your translations.
                    </span>
                    <span
                      className={
                        overLimit
                          ? "font-medium text-red-600 dark:text-red-400"
                          : "text-zinc-500 dark:text-zinc-400"
                      }
                    >
                      {notes.length}/{MAX_PROFILE_NOTES}
                    </span>
                  </div>
                </div>

                {error && (
                  <div
                    role="alert"
                    className="rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-800 dark:border-red-900/60 dark:bg-red-950/40 dark:text-red-200"
                  >
                    {error}
                  </div>
                )}

                <Button
                  type="button"
                  size="lg"
                  disabled={!canSave}
                  onClick={() => void saveProfile()}
                  className="w-full"
                >
                  {saving && (
                    <span
                      aria-hidden
                      className="mr-2 inline-block h-4 w-4 animate-spin rounded-full border-2 border-white/30 border-t-white"
                    />
                  )}
                  {saving ? "Saving…" : "Save context"}
                </Button>
              </div>
            </motion.aside>
          </>
        )}
      </AnimatePresence>

      <AnimatePresence>
        {successMessage && (
          <motion.div
            initial={{ opacity: 0, y: 16 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: 16 }}
            transition={{ duration: 0.2 }}
            className="fixed bottom-6 left-1/2 z-[60] -translate-x-1/2 rounded-full border border-emerald-200 bg-emerald-50 px-4 py-2 text-sm font-medium text-emerald-800 shadow-lg dark:border-emerald-900/60 dark:bg-emerald-950/80 dark:text-emerald-200"
            role="status"
          >
            {successMessage}
          </motion.div>
        )}
      </AnimatePresence>
    </>
  );
}
