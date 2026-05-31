import type { Metadata } from "next";

import { ConsolePageClient } from "@/components/console/ConsolePageClient";

export const metadata: Metadata = {
  title: "Console",
  description: "Read Between the Lines translation console",
};

export default function ConsolePage() {
  return <ConsolePageClient />;
}
