"use client";

import { ShieldCheck } from "lucide-react";
import { Girando } from "@/components/Girando";
import { useState } from "react";
import { Botao } from "@/components/Botao";
import { Mensagem } from "@/components/Mensagem";

// LGPD: antes de guardar qualquer coisa, a pessoa lê o que fica guardado e para quê, e aceita (docs/seguranca-lgpd.md).
export function Consentimento({ onAceitar, onSair }: { onAceitar: () => Promise<void>; onSair: () => void }) {
  const [marcado, setMarcado] = useState(false);
  const [enviando, setEnviando] = useState(false);
  const [erro, setErro] = useState<string>();

  async function aceitar() {
    setEnviando(true); setErro(undefined);
    try { await onAceitar(); } catch (e) { setErro((e as { mensagem?: string }).mensagem ?? "Não deu para salvar agora. Tente de novo."); }
    finally { setEnviando(false); }
  }

  return (
    <section aria-labelledby="titulo-consentimento" className="surge border-l-4 border-amarelo-sol py-2 pl-6">
      <h2 id="titulo-consentimento" className="flex items-center gap-2 text-xl font-semibold"><ShieldCheck size={22} strokeWidth={1.5} aria-hidden="true" className="text-azul-rio" /> Antes de começar</h2>
      <p className="mt-2 max-w-prose text-cinza-texto">Para montar a sua agenda, a gente guarda:</p>
      <ul className="mt-2 grid max-w-prose list-disc gap-1 pl-5">
        <li>os seus trajetos: nome, dias, horário, linha e os pontos de embarque e de descida;</li>
        <li>se você quer receber o aviso por e-mail e com quantos minutos de antecedência.</li>
      </ul>
      <p className="mt-3 max-w-prose text-sm text-cinza-texto">
        O seu nome, CPF, e-mail e senha ficam só no serviço de login, e o CPF aparece mascarado na tela. A gente usa o e-mail apenas para mandar os avisos que você ligar,
        por meio de um serviço de envio de e-mail. Nunca guardamos a localização do seu aparelho. Você pode apagar tudo quando quiser.
      </p>
      <label className="mt-4 flex min-h-10 items-center gap-3 font-medium">
        <input type="checkbox" checked={marcado} onChange={(e) => setMarcado(e.target.checked)} className="size-6 shrink-0 accent-azul-rio" />
        Li e aceito que esses dados sejam guardados para a minha agenda.
      </label>
      {erro && <Mensagem tom="erro" compacta className="mt-3">{erro}</Mensagem>}
      <div className="mt-4 flex flex-wrap gap-2">
        <Botao variante="principal" tamanho="m" disabled={!marcado || enviando} onClick={aceitar}>{enviando && <Girando />} Aceitar e continuar</Botao>
        <Botao tamanho="m" onClick={onSair}>Agora não, sair</Botao>
      </div>
    </section>
  );
}
