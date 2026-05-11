import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "fx-ai-trader",
  description: "AI-assisted FX trading research platform",
};

export default function RootLayout({
  children,
}: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en">
      <body className="antialiased">{children}</body>
    </html>
  );
}
