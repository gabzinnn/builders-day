import type { Metadata } from "next";
import { IBM_Plex_Mono, Public_Sans } from "next/font/google";
import { Acessibilidade } from "@/components/Acessibilidade";
import { AvisoPreview } from "@/components/AvisoPreview";
import { Cabecalho } from "@/components/Cabecalho";
import { Rodape } from "@/components/Rodape";
import { VigiaSessao } from "@/components/VigiaSessao";
import "./globals.css";

const publicSans = Public_Sans({ variable: "--font-public-sans", subsets: ["latin"] });
const plexMono = IBM_Plex_Mono({ variable: "--font-plex-mono", subsets: ["latin"], weight: ["500", "700"] });

export const metadata: Metadata = {
  title: "No Ponto · Quando o ônibus chega",
  description: "Previsão de chegada dos ônibus do Rio. Dados: SMTR, Prefeitura do Rio de Janeiro.",
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html lang="pt-BR" className={`${publicSans.variable} ${plexMono.variable} h-full antialiased`}>
      <body className="min-h-full flex flex-col font-sans text-base">
        {/* O alto contraste inverte só este bloco; o botão de acessibilidade fica de fora, para não rolar junto nem inverter. */}
        <div id="app-raiz" className="flex min-h-full flex-1 flex-col overflow-x-clip">
          <VigiaSessao />
          <AvisoPreview />
          <Cabecalho />
          <main className="mx-auto w-full max-w-[1040px] flex-1 px-4 py-8">{children}</main>
          <Rodape />
        </div>
        <Acessibilidade />
      </body>
    </html>
  );
}
