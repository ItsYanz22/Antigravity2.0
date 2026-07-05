import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Gemma Nexus — Your Local AI Computer Agent",
  description: "Autonomous desktop AI agent powered by Gemma 4 with RAG search, multi-step function calling, and vision.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" className="dark" suppressHydrationWarning>
      <body className="antialiased bg-background text-foreground h-screen w-screen overflow-hidden" suppressHydrationWarning>
        {children}
      </body>
    </html>
  );
}
