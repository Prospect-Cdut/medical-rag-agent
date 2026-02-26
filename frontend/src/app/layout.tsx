import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Medical RAG Agent",
  description: "Bilingual medical assistant powered by RAG + Agent",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
