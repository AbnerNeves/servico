import type { Metadata } from "next";
import { Inter } from "next/font/google";
import "./globals.css";
import { Providers } from "./providers";

const inter = Inter({
  subsets: ["latin"],
  variable: "--font-inter",
  display: "swap",
});

export const metadata: Metadata = {
  title: "Passagem de Serviço — Cadernos de Automação",
  description:
    "Sistema de passagem de serviço por posto para registro de atividades, ocorrências e pendências da equipe de automação.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="pt-BR" className={inter.variable}>
      <body className="min-h-screen bg-surface-page text-neutral-dark antialiased">
        <Providers>{children}</Providers>
      </body>
    </html>
  );
}
