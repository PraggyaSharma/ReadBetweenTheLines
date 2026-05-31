import type { Metadata } from "next";
import { Inter } from "next/font/google";

import { Header } from "@/components/Header";
import "./globals.css";

const inter = Inter({
  subsets: ["latin"],
  variable: "--font-inter",
});

export const metadata: Metadata = {
  title: {
    default: "Read Between the Lines — Decode what they meant",
    template: "%s | Read Between the Lines",
  },
  description:
    "Decode what they meant — not who they are. AI communication-style analyzer with Deep Read and Quick Read modes.",
  keywords: [
    "communication",
    "relationship",
    "AI analyzer",
    "Deep Read",
    "Quick Read",
  ],
  openGraph: {
    title: "Read Between the Lines",
    description: "Decode what they meant — not who they are.",
    type: "website",
  },
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" className={`${inter.variable} h-full antialiased`}>
      <body className="min-h-full flex flex-col bg-zinc-50 text-zinc-900 font-sans dark:bg-zinc-950 dark:text-zinc-100">
        <Header />
        {children}
      </body>
    </html>
  );
}
