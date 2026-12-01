import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "GroundCheck | Evaluation workspace",
  description: "Claim-level AI groundedness evaluation.",
};

export default function RootLayout({children}: Readonly<{children: React.ReactNode}>) {
  return <html lang="en"><body>{children}</body></html>;
}
