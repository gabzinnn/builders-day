"use client";

import { X } from "lucide-react";
import { useEffect, useState } from "react";
import { buscarSentidos, type Baldeacao, type Sentido } from "@/lib/api";

const campo = "mt-1 block min-h-12 w-full rounded-p border border-linha bg-white px-3 py-2 text-base text-azul-noite disabled:bg-nevoa";

// "+ Fazer baldeação": o segundo ônibus do trajeto. Devolve a baldeação completa (ou undefined enquanto falta escolher algo).
export function TrechoTroca({ inicial, linhas, desceEm, onMudar, onRemover }: {
  inicial?: Baldeacao; linhas: string[]; desceEm?: string; onMudar: (b: Baldeacao | undefined) => void; onRemover: () => void;
}) {
  const [linha, setLinha] = useState(inicial?.linha ?? "");
  const [sentidos, setSentidos] = useState<{ linha: string; lista: Sentido[] }>();
  const [shape, setShape] = useState("");
  const [embarque, setEmbarque] = useState(inicial?.embarque.stop_id ?? "");
  const [descida, setDescida] = useState(inicial?.destino.stop_id ?? "");
  const [troca, setTroca] = useState(String(inicial?.minutos_troca ?? 2));

  useEffect(() => {
    if (!linha) return;
    let vivo = true;
    buscarSentidos(linha).then((lista) => {
      if (!vivo) return;
      setSentidos({ linha, lista });
      const comOsDois = lista.find((s) => { const a = s.pontos.findIndex((p) => p.stop_id === embarque); return a >= 0 && s.pontos.slice(a + 1).some((p) => p.stop_id === descida); });
      setShape((comOsDois ?? lista[0])?.shape_id ?? "");
      if (!comOsDois) { setEmbarque(""); setDescida(""); }
    }).catch(() => vivo && setSentidos({ linha, lista: [] }));
    return () => { vivo = false; };
    // embarque e descida só servem para achar o sentido na primeira carga
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [linha]);

  const lista = sentidos?.linha === linha ? sentidos.lista : [];
  const sentido = lista.find((s) => s.shape_id === shape);
  const iEmb = sentido?.pontos.findIndex((p) => p.stop_id === embarque) ?? -1;
  const paradas = sentido && iEmb >= 0 ? sentido.pontos.slice(iEmb + 1) : [];
  const emb = sentido?.pontos[iEmb];
  const des = paradas.find((p) => p.stop_id === descida);
  const minutos = Number(troca);

  useEffect(() => {
    onMudar(emb && des && troca !== "" && minutos >= 0 && minutos <= 30
      ? { linha, embarque: { stop_id: emb.stop_id, nome: emb.nome }, destino: { stop_id: des.stop_id, nome: des.nome }, minutos_troca: minutos } : undefined);
    // onMudar muda a cada render de quem chama
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [linha, emb?.stop_id, des?.stop_id, troca]);

  return (
    <fieldset className="grid gap-4 border-l-4 border-amarelo-sol py-1 pl-5 sm:col-span-2 sm:grid-cols-2">
      <legend className="sr-only">Baldeação: o segundo ônibus</legend>
      <div className="flex items-center justify-between gap-2 sm:col-span-2">
        <p className="font-semibold">Depois você troca para</p>
        <button type="button" onClick={onRemover} className="flex min-h-10 items-center gap-1 text-sm text-azul-rio"><X size={16} aria-hidden="true" /> Sem baldeação</button>
      </div>
      <label className="text-sm font-medium">Linha do segundo ônibus
        <input className={`${campo} font-mono`} list="linhas-troca" value={linha} onChange={(e) => setLinha(e.target.value.trim())} placeholder="Ex.: 485" autoComplete="off" />
        <datalist id="linhas-troca">{linhas.map((l) => <option key={l} value={l} />)}</datalist>
      </label>
      <label className="text-sm font-medium">Sentido
        <select className={campo} value={shape} onChange={(e) => { setShape(e.target.value); setEmbarque(""); setDescida(""); }} disabled={lista.length === 0}>
          {lista.length === 0 && <option value="">{!linha ? "Escolha a linha primeiro" : sentidos?.linha === linha ? "Linha não encontrada" : "Carregando…"}</option>}
          {lista.map((s) => <option key={s.shape_id} value={s.shape_id}>Rumo a {s.destino}</option>)}
        </select>
      </label>
      <label className="text-sm font-medium">Ponto onde você pega o segundo
        <select className={campo} value={embarque} onChange={(e) => { setEmbarque(e.target.value); setDescida(""); }} disabled={!sentido}>
          <option value="">Escolha o ponto{desceEm ? ` (você desce em ${desceEm})` : ""}</option>
          {sentido?.pontos.slice(0, -1).map((p, i) => <option key={`${p.stop_id}-${i}`} value={p.stop_id}>{p.nome}</option>)}
        </select>
      </label>
      <label className="text-sm font-medium">Ponto onde você desce no fim
        <select className={campo} value={descida} onChange={(e) => setDescida(e.target.value)} disabled={paradas.length === 0}>
          <option value="">Escolha o ponto</option>
          {paradas.map((p, i) => <option key={`${p.stop_id}-${i}`} value={p.stop_id}>{p.nome}</option>)}
        </select>
      </label>
      <label className="text-sm font-medium">Minutos andando entre os dois pontos
        <input type="number" inputMode="numeric" min={0} max={30} required className={`${campo} font-mono`} value={troca} placeholder="Ex.: 2"
          onChange={(e) => setTroca(e.target.value.replace(/[^0-9]/g, "").slice(0, 2))} />
      </label>
      <p className="self-end text-xs text-cinza-texto sm:pb-3">A gente calcula a hora de sair a partir do segundo ônibus: você pega o primeiro mais tarde que ainda chega à troca com 3 min de folga, sem esperar à toa.</p>
    </fieldset>
  );
}
