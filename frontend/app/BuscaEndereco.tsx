"use client";

import { useState } from "react";
import { Search } from "lucide-react";
import { Botao } from "@/components/Botao";
import { Mensagem } from "@/components/Mensagem";
import { buscarEndereco, type Lugar } from "@/lib/geocodificar";

export function BuscaEndereco({ onEscolher, rotulo = "Ou digite um endereço", placeholder = "Ex.: Rua Dias da Cruz, Méier" }: {
  onEscolher: (lugar: Lugar) => void; rotulo?: string; placeholder?: string;
}) {
  const [texto, setTexto] = useState("");
  const [carregando, setCarregando] = useState(false);
  const [opcoes, setOpcoes] = useState<Lugar[]>();
  const [erro, setErro] = useState<string>();

  async function buscar() {
    if (texto.trim().length < 4) return setErro("Escreva o endereço com a rua e o bairro, por exemplo: Rua Dias da Cruz, Méier.");
    setCarregando(true); setErro(undefined); setOpcoes(undefined);
    try {
      const achados = await buscarEndereco(texto.trim());
      if (achados.length === 0) setErro("Não achei esse endereço no Rio. Tente com o nome da rua e o bairro.");
      else setOpcoes(achados);
    } catch {
      setErro("Não deu para buscar o endereço agora. Escolha o ponto na lista ou tente de novo.");
    } finally {
      setCarregando(false);
    }
  }

  return (
    <div className="sm:col-span-2">
      <div role="search" className="grid gap-2 sm:grid-cols-[1fr_auto] sm:items-end">
        <label className="min-w-0 text-sm font-medium">{rotulo}
          <input type="search" value={texto} onChange={(e) => setTexto(e.target.value)} onKeyDown={(e) => { if (e.key === "Enter") { e.preventDefault(); buscar(); } }} autoComplete="street-address" placeholder={placeholder}
            className="mt-1 block min-h-12 w-full rounded-p border border-linha bg-white px-3 py-2 text-azul-noite" />
        </label>
        <Botao variante="principal" tamanho="m" onClick={buscar} disabled={carregando}>
          <Search size={18} strokeWidth={1.5} aria-hidden="true" /> {carregando ? "Procurando…" : "Buscar endereço"}
        </Botao>
      </div>
      <p className="mt-1 text-xs text-cinza-texto">O endereço que você digita é enviado ao OpenStreetMap para achar o lugar. A gente não guarda nada.</p>
      <div aria-live="polite">
        {erro && <Mensagem tom="atencao" role="alert" compacta className="mt-2">{erro}</Mensagem>}
        {opcoes && (
          <div className="mt-2">
            <p className="text-sm font-medium">É este? Toque para usar:</p>
            <ul className="mt-1 grid gap-2">
              {opcoes.map((o) => (
                <li key={`${o.lat}-${o.lng}`}>
                  <button type="button" onClick={() => { setOpcoes(undefined); onEscolher(o); }}
                    className="min-h-12 w-full rounded-p border border-linha bg-white px-3 py-2 text-left text-sm transition-colors hover:border-azul-rio hover:bg-azul-claro">{o.nome}</button>
                </li>
              ))}
            </ul>
          </div>
        )}
      </div>
    </div>
  );
}
