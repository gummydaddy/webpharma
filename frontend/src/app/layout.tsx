import type { Metadata } from "next";
import { Providers } from "@/components/providers";
import "./globals.css";

export const metadata: Metadata = {
  title: "WebPharma — Pan-India Pharmacy SaaS & Medicine Intelligence",
  description:
    "Standardized digital infrastructure, shared medicine catalogue, compliance vault, and batch-level inventory management for Indian pharmacies.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en">
      <body className="antialiased min-h-screen">
        <Providers>{children}</Providers>
      </body>
    </html>
  );
}
