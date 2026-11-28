"use client";

import { useEffect, useRef, useState } from "react";
import axios from "axios";
import { Girando } from "@/components/Girando";
import { Search } from "lucide-react";
import { Botao } from "@/components/Botao";
import { Mensagem } from "@/components/Mensagem";
import { buscarEndereco, type Lugar } from "@/lib/geocodificar";

export function BuscaEndereco({ onEscolher, rotulo = "Ou digite um endereço", placeholder = "Ex.: Rua Dias da Cruz, Méier" }: {
  onEscolher: (lugar: Lugar) => void; rotulo?: string; placeholder?: string;
}) {
  const [texto, setTexto] = useState("");
  const [carregando, setCarregando] = useState(false);
  const [erro, setErro] = useState<string>();
  const [sugestoes, setSugestoes] = useState<Lugar[]>([]);
  const pedido = useRef<AbortController>(null); // busca em andamento; a anterior é cancelada quando a pessoa digita mais

  // Sugestões enquanto digita: espera 350 ms parada, mínimo de 3 letras, cancela a busca anterior e ignora resposta atrasada.
  useEffect(() => {
    pedido.current?.abort();
    const t = texto.trim();
    if (t.length < 3) { setSugestoes([]); return; }
    const ctl = new AbortController();
    pedido.current = ctl;
    const espera = setTimeout(async () => {
      try {
        const achados = await buscarEndereco(t, ctl.signal, 5);
        if (!ctl.signal.aborted) setSugestoes(achados);
      } catch (e) {
        if (!axios.isCancel(e)) setSugestoes([]); // sugestão é só ajuda: se falhar, o botão "Buscar endereço" continua valendo
      }
    }, 350);
    return () => { clearTimeout(espera); ctl.abort(); };
  }, [texto]);

  function escolher(lugar: Lugar) {
    pedido.current?.abort(); setSugestoes([]); setErro(undefined); onEscolher(lugar);
  }

  async function buscar() {
    if (texto.trim().length < 4) return setErro("Escreva o endereço com a rua e o bairro, por exemplo: Rua Dias da Cruz, Méier.");
    pedido.current?.abort(); setSugestoes([]);
    setCarregando(true); setErro(undefined);
    try {
      const achados = await buscarEndereco(texto.trim());
      // Um clique só: o primeiro resultado é o mais relevante e já vale. Se não for o lugar, o cartão escolhido tem "Trocar".
      if (achados.length === 0) setErro("Não achei esse endereço no Rio. Tente com o nome da rua e o bairro.");
      else onEscolher(achados[0]);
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
          {carregando ? <Girando /> : <Search size={18} strokeWidth={1.5} aria-hidden="true" />} Buscar endereço
        </Botao>
      </div>
      {sugestoes.length > 0 && (
        <ul aria-label="Sugestões de endereço" className="mt-2 divide-y divide-linha rounded-p border border-linha bg-white">
          {sugestoes.map((l) => (
            <li key={`${l.lat},${l.lng}`}>
              <button type="button" onClick={() => escolher(l)} className="min-h-12 w-full px-3 py-2 text-left text-sm text-azul-noite hover:bg-gray-50">{l.nome}</button>
            </li>
          ))}
        </ul>
      )}
      <p className="mt-1 text-xs text-cinza-texto">O que você digita é enviado ao OpenStreetMap para sugerir e achar o lugar. A gente não guarda nada.</p>
      <div aria-live="polite">
        {erro && <Mensagem tom="atencao" role="alert" compacta className="mt-2">{erro}</Mensagem>}
      </div>
    </div>
  );
}
