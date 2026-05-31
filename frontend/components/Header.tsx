import Link from "next/link";

import { Button } from "@/components/ui/button";

export function Header() {
  return (
    <header className="sticky top-0 z-50 border-b border-zinc-200/80 bg-white/80 backdrop-blur-md dark:border-zinc-800/80 dark:bg-zinc-950/80">
      <div className="mx-auto flex h-16 max-w-6xl items-center justify-between px-6">
        <Link href="/" className="text-lg font-semibold tracking-tight text-zinc-900 dark:text-zinc-50">
          Read Between the Lines
        </Link>

        <nav>
          <Link href="/console">
            <Button variant="ghost" size="sm">
              Console
            </Button>
          </Link>
        </nav>
      </div>
    </header>
  );
}
