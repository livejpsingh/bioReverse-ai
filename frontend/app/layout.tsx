import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "BioReverse AI | Research workspace",
  description: "Scientific literature and exploratory biology research workspace.",
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
