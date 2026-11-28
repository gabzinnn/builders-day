import type { Metadata } from "next";
import { IBM_Plex_Mono, Public_Sans } from "next/font/google";
import { AvisoPreview } from "@/components/AvisoPreview";
import { Cabecalho } from "@/components/Cabecalho";
import { Rodape } from "@/components/Rodape";
import "./globals.css";

const publicSans = Public_Sans({ subsets: ["latin"], variable: "--fonte-texto" });
const plexMono = IBM_Plex_Mono({ subsets: ["latin"], weight: ["400", "500"], variable: "--fonte-mono" });

export const metadata: Metadata = {
  title: "No Ponto",
  description: "Quando o próximo ônibus chega, o que saiu do planejado e o que vale avisar. Protótipo do Desafio Rio.",
  icons: { icon: "/favicon.svg" },
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="pt-BR" className={`${publicSans.variable} ${plexMono.variable} h-full antialiased`}>
      <body className="min-h-full flex flex-col font-sans">
        <AvisoPreview />
        <Cabecalho />
        <main className="mx-auto w-full max-w-[1040px] flex-1 px-4 py-8">{children}</main>
        <Rodape />
      </body>
    </html>
  );
}
