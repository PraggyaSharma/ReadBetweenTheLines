"use client";

import { useState } from "react";

import { ConsoleLayout } from "@/components/console/ConsoleLayout";
import { HistoryDrawer } from "@/components/console/HistoryDrawer";
import { ProfilePanel } from "@/components/console/ProfilePanel";
import { historyItemToSnapshot } from "@/hooks/useHistory";
import type { HistoryItem } from "@/hooks/types";
import { Button } from "@/components/ui/button";

export function ConsolePageClient() {
  const [profileOpen, setProfileOpen] = useState(false);
  const [historyOpen, setHistoryOpen] = useState(false);
  const [historySnapshot, setHistorySnapshot] = useState(
    null as ReturnType<typeof historyItemToSnapshot> | null,
  );
  const [historyRefreshToken, setHistoryRefreshToken] = useState(0);

  const handleSelectHistory = (item: HistoryItem) => {
    setHistorySnapshot(historyItemToSnapshot(item));
  };

  return (
    <>
      <div className="mx-auto flex w-full max-w-3xl justify-end gap-2 px-4 pt-6 sm:px-6">
        <Button
          type="button"
          variant="outline"
          size="sm"
          onClick={() => setHistoryOpen(true)}
        >
          History
        </Button>
        <Button
          type="button"
          variant="outline"
          size="sm"
          onClick={() => setProfileOpen(true)}
        >
          Relationship Context
        </Button>
      </div>

      <ConsoleLayout
        historySnapshot={historySnapshot}
        onClearHistorySnapshot={() => setHistorySnapshot(null)}
        onTranslationDone={() => setHistoryRefreshToken((value) => value + 1)}
      />

      <HistoryDrawer
        open={historyOpen}
        onClose={() => setHistoryOpen(false)}
        onSelect={handleSelectHistory}
        refreshToken={historyRefreshToken}
      />
      <ProfilePanel open={profileOpen} onClose={() => setProfileOpen(false)} />
    </>
  );
}
