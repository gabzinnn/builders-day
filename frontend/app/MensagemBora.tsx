import { HelpCircle, TriangleAlert } from "lucide-react";
import { BotaoOuvir } from "@/components/BotaoOuvir";
import { AvatarBora } from "@/components/OnibusBora";
import { PassosDoAgente } from "@/components/PassosDoAgente";
import type { RespostaBora } from "@/lib/tipos";

// A fala do Bora: o texto (que também é lido em voz alta e anunciado a quem usa leitor de tela) e o que ele consultou.
// As opções e o mapa ficam em quem chama, só na resposta mais recente.
export function MensagemBora({ resposta, texto, children }: { resposta?: RespostaBora; texto: string; children?: React.ReactNode }) {
  const aviso = resposta && resposta.situacao !== "ok";
  return (
    <li className="flex max-w-[96%] items-start gap-2 justify-self-start">
      <AvatarBora />
      <div className="min-w-0 flex-1">
      <div className={`rounded-cartao rounded-tl-none p-4 ${aviso ? "bg-atencao-fundo" : "bg-white shadow-sm"}`}>
        <p className="mb-1 flex items-center gap-1 text-xs font-semibold text-cinza-texto">
          <span className="sr-only">Bora respondeu:</span>
          <span aria-hidden="true">Bora</span>
          {resposta?.pergunta_de_volta && <span className="inline-flex items-center gap-1 rounded-p bg-azul-claro px-2 py-0.5 text-azul-noite"><HelpCircle size={14} strokeWidth={1.5} aria-hidden="true" /> quer saber</span>}
          {aviso && <span className="inline-flex items-center gap-1 text-atencao"><TriangleAlert size={14} strokeWidth={1.5} aria-hidden="true" /> {resposta.situacao === "texto_reprovado" ? "tempos não confirmados" : "indisponível agora"}</span>}
        </p>
        <p className="whitespace-pre-line text-base">{texto}</p>
        <div className="mt-3 flex flex-wrap items-center gap-2"><BotaoOuvir texto={texto} /></div>
      </div>
      {children}
      {resposta && resposta.passos.length > 0 && (
        <div className="mt-2"><PassosDoAgente passos={resposta.passos} titulo="Como o Bora chegou nessa resposta" /></div>
      )}
      {resposta?.situacao === "ok" && <p className="mt-2 text-xs text-cinza-texto">Fonte: {resposta.fonte} · {resposta.modo === "replay" ? "replay" : "ao vivo"} · modelo {resposta.modelo}</p>}
      </div>
    </li>
  );
}
