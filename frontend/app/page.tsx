import Link from "next/link";

import { Button } from "@/components/ui/button";
import { Card, CardDescription, CardTitle } from "@/components/ui/card";

export default function Home() {
  return (
    <div className="flex flex-1 flex-col">
      <div className="pointer-events-none absolute inset-x-0 top-0 -z-10 h-[480px] bg-gradient-to-b from-brand-50 via-zinc-50 to-zinc-50" />

      <main className="mx-auto flex w-full max-w-6xl flex-1 flex-col px-6 py-16 sm:py-24">
        <section className="mx-auto max-w-3xl text-center">
          <p className="mb-4 text-sm font-medium uppercase tracking-widest text-brand-600">
            Communication-style analyzer
          </p>
          <h1 className="mb-4 text-5xl font-bold tracking-tight text-zinc-900 sm:text-6xl">
            Read Between the Lines
          </h1>
          <p className="mb-10 text-lg text-zinc-600 sm:text-xl">
            Decode what they meant — not who they are.
          </p>
          <Link href="/console">
            <Button size="lg">Open console</Button>
          </Link>
        </section>

        <section className="mt-20 grid gap-6 sm:grid-cols-2">
          <Card>
            <p className="text-xs font-semibold uppercase tracking-wider text-brand-600">
              Mode 1
            </p>
            <CardTitle className="mt-2">Deep Read</CardTitle>
            <CardDescription>
              Reads between the lines. When a message feels indirect, layered, or
              emotionally coded, Deep Read surfaces the implied meaning, tone, and
              what might be left unsaid — without reducing anyone to a stereotype.
            </CardDescription>
          </Card>

          <Card>
            <p className="text-xs font-semibold uppercase tracking-wider text-brand-600">
              Mode 2
            </p>
            <CardTitle className="mt-2">Quick Read</CardTitle>
            <CardDescription>
              Cuts through the noise. When someone communicates in short, direct
              bursts, Quick Read expands the intent into fuller context so you can
              respond with clarity instead of guessing.
            </CardDescription>
          </Card>
        </section>

        <section className="mx-auto mt-16 max-w-2xl text-center">
          <p className="text-sm text-zinc-500">
            Both modes reflect communication style, not gender. Pick the lens that
            matches how the message was written — not who wrote it.
          </p>
        </section>
      </main>

      <footer className="border-t border-zinc-200/80 py-8 text-center text-sm text-zinc-500">
        Modes reflect communication style, not gender.
      </footer>
    </div>
  );
}
