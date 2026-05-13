import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Vela Customer Demo",
  description: "Barebone customer-side demo app for Vela Phase 1 MCP."
};

export default function RootLayout({
  children
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
