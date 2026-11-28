"use client";

import { Plus, Save } from "lucide-react";
import { Girando } from "@/components/Girando";
import { useEffect, useState } from "react";
import { Botao } from "@/components/Botao";
import { Mensagem } from "@/components/Mensagem";
import { TrechoTroca } from "./TrechoTroca";
import { buscarLinhas, buscarSentidos, type Baldeacao, type Dia, type Modo, type Rotina, type Sentido } from "@/lib/api";

const MAX_MINUTOS = 120; // de casa até o ponto (o backend aceita o mesmo limite)

export const DIAS: { id: Dia; curto: string; nome: string }[] = [
  { id: "seg", curto: "Seg", nome: "Segunda" }, { id: "ter", curto: "Ter", nome: "Terça" }, { id: "qua", curto: "Qua", nome: "Quarta" },
  { id: "qui", curto: "Qui", nome: "Quinta" }, { id: "sex", curto: "Sex", nome: "Sexta" }, { id: "sab", curto: "Sáb", nome: "Sábado" },
  { id: "dom", curto: "Dom", nome: "Domingo" },
];
const MARCOS = [15, 10, 5, 3, 0];
const campo = "mt-1 block min-h-12 w-full rounded-p border border-linha bg-white px-3 py-2 text-base text-azul-noite disabled:bg-nevoa";
const chip = (ligado: boolean) => `min-h-10 min-w-12 rounded-p border px-3 text-sm font-medium ${ligado ? "border-azul-rio bg-azul-rio text-white" : "border-linha bg-white text-azul-noite hover:bg-nevoa"}`;

// Um trajeto da agenda: em que dias e a que horas, qual linha, onde embarca e onde desce, e quando avisar por e-mail.
export function EditorRotina({ inicial, modo, onSalvar, onCancelar }: {
  inicial?: Rotina; modo: Modo; onSalvar: (r: Rotina) => Promise<void>; onCancelar: () => void;
}) {
  const [nome, setNome] = useState(inicial?.nome ?? "");
  const [dias, setDias] = useState<Dia[]>(inicial?.dias ?? ["seg", "ter", "qua", "qui", "sex"]);
  const [hora, setHora] = useState(inicial?.hora ?? "07:30");
  const [linhas, setLinhas] = useState<string[]>([]);
  const [linha, setLinha] = useState(inicial?.linha ?? "");
  const [sentidos, setSentidos] = useState<{ linha: string; lista: Sentido[] }>();
  const [shape, setShape] = useState("");
  const [embarque, setEmbarque] = useState(inicial?.origem.stop_id ?? "");
  const [descida, setDescida] = useState(inicial?.destino.stop_id ?? "");
  // Texto, não número: assim o campo pode ficar vazio enquanto a pessoa digita (com número ele voltava sempre para 0).
  const [minutos, setMinutos] = useState(inicial ? String(inicial.minutos_ate_o_ponto) : "");
  const [avisar, setAvisar] = useState(inicial?.avisar ?? true);
  const [marcos, setMarcos] = useState<number[]>(inicial?.avisos_min ?? [5, 3]);
  const [comTroca, setComTroca] = useState(!!inicial?.baldeacao);
  const [troca, setTroca] = useState<Baldeacao | undefined>(inicial?.baldeacao ?? undefined);
  const [enviando, setEnviando] = useState(false);
  const [erro, setErro] = useState<string>();

  useEffect(() => { buscarLinhas(modo).then((r) => setLinhas(r.linhas)).catch(() => {}); }, [modo]);

  // Ao escolher a linha, carrega os sentidos e já abre no que passa pelos pontos da rotina (quando editando).
  useEffect(() => {
    if (!linha) return;
    let vivo = true;
    buscarSentidos(linha).then((lista) => {
      if (!vivo) return;
      setSentidos({ linha, lista });
      const comOsDois = lista.find((s) => {
        const a = s.pontos.findIndex((p) => p.stop_id === embarque), b = s.pontos.findIndex((p) => p.stop_id === descida);
        return a >= 0 && b > a;
      });
      setShape((comOsDois ?? lista[0])?.shape_id ?? "");
      if (!comOsDois) { setEmbarque(""); setDescida(""); }
    }).catch(() => vivo && setSentidos({ linha, lista: [] }));
    return () => { vivo = false; };
    // embarque e descida só servem para achar o sentido na primeira carga
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [linha]);

  const lista = sentidos?.linha === linha ? sentidos.lista : [];
  const sentido = lista.find((s) => s.shape_id === shape);
  const iEmbarque = sentido?.pontos.findIndex((p) => p.stop_id === embarque) ?? -1;
  const paradasDescida = sentido && iEmbarque >= 0 ? sentido.pontos.slice(iEmbarque + 1) : [];
  const origem = sentido?.pontos[iEmbarque];
  const destino = paradasDescida.find((p) => p.stop_id === descida);

  function alternar<T>(lista: T[], item: T) { return lista.includes(item) ? lista.filter((x) => x !== item) : [...lista, item]; }

  async function salvar(e: React.FormEvent) {
    e.preventDefault();
    if (!nome.trim()) return setErro("Dê um nome ao trajeto, por exemplo: Ida para o trabalho.");
    if (dias.length === 0) return setErro("Marque pelo menos um dia da semana.");
    if (!origem || !destino) return setErro("Escolha a linha, o ponto onde você embarca e o ponto onde desce.");
    const minutosAtePonto = Number(minutos);
    if (minutos.trim() === "" || !Number.isInteger(minutosAtePonto) || minutosAtePonto < 0 || minutosAtePonto > MAX_MINUTOS)
      return setErro(`Diga quantos minutos você leva de casa até o ponto: um número de 0 a ${MAX_MINUTOS}.`);
    if (comTroca && !troca) return setErro("Complete a baldeação (linha, os dois pontos e os minutos andando) ou toque em Sem baldeação.");
    if (avisar && marcos.length === 0) return setErro("Escolha com quantos minutos quer o aviso, ou desligue o aviso por e-mail.");
    setEnviando(true); setErro(undefined);
    try {
      await onSalvar({
        nome: nome.trim(), dias: DIAS.map((d) => d.id).filter((d) => dias.includes(d)), hora, linha,
        origem: { stop_id: origem.stop_id, nome: origem.nome }, destino: { stop_id: destino.stop_id, nome: destino.nome },
        minutos_ate_o_ponto: minutosAtePonto, baldeacao: comTroca ? troca : null, avisar, avisos_min: [...marcos].sort((a, b) => b - a),
      });
    } catch (falha) {
      setErro((falha as { mensagem?: string }).mensagem ?? "Não deu para salvar agora. Tente de novo.");
    } finally {
      setEnviando(false);
    }
  }

  return (
    <form onSubmit={salvar} className="surge grid gap-5 border-l-4 border-amarelo-sol py-2 pl-5 sm:grid-cols-2 sm:pl-7" aria-label={inicial ? `Editar ${inicial.nome}` : "Novo trajeto"}>
      <label className="text-sm font-medium sm:col-span-2">Nome do trajeto
        <input className={campo} value={nome} onChange={(e) => setNome(e.target.value)} maxLength={40} placeholder="Ex.: Ida para o trabalho" />
      </label>

      <fieldset className="sm:col-span-2">
        <legend className="text-sm font-medium">Em que dias</legend>
        <div className="mt-1 flex flex-wrap gap-2">
          {DIAS.map((d) => (
            <button key={d.id} type="button" aria-pressed={dias.includes(d.id)} aria-label={d.nome} onClick={() => setDias(alternar(dias, d.id))} className={chip(dias.includes(d.id))}>{d.curto}</button>
          ))}
        </div>
      </fieldset>

      <label className="text-sm font-medium">A que horas você pega o ônibus
        <input type="time" className={`${campo} font-mono`} value={hora} onChange={(e) => setHora(e.target.value)} required />
      </label>
      <label className="text-sm font-medium">Minutos de casa até o ponto
        <input type="number" inputMode="numeric" min={0} max={MAX_MINUTOS} step={1} required placeholder="Ex.: 5" className={`${campo} font-mono`}
          value={minutos} onChange={(e) => setMinutos(e.target.value.replace(/[^0-9]/g, "").slice(0, 3))} />
      </label>

      <label className="text-sm font-medium">Linha
        <input className={`${campo} font-mono`} list="linhas-agenda" value={linha} onChange={(e) => setLinha(e.target.value.trim())} placeholder="Ex.: 371" autoComplete="off" />
        <datalist id="linhas-agenda">{linhas.map((l) => <option key={l} value={l} />)}</datalist>
      </label>
      <label className="text-sm font-medium">Sentido
        <select className={campo} value={shape} onChange={(e) => { setShape(e.target.value); setEmbarque(""); setDescida(""); }} disabled={lista.length === 0}>
          {lista.length === 0 && <option value="">{!linha ? "Escolha a linha primeiro" : sentidos?.linha === linha ? "Linha não encontrada" : "Carregando…"}</option>}
          {lista.map((s) => <option key={s.shape_id} value={s.shape_id}>Rumo a {s.destino}</option>)}
        </select>
      </label>
      <label className="text-sm font-medium">Ponto onde você embarca
        <select className={campo} value={embarque} onChange={(e) => { setEmbarque(e.target.value); setDescida(""); }} disabled={!sentido}>
          <option value="">Escolha o ponto</option>
          {sentido?.pontos.slice(0, -1).map((p, i) => <option key={`${p.stop_id}-${i}`} value={p.stop_id}>{p.nome}</option>)}
        </select>
      </label>
      <label className="text-sm font-medium">{comTroca ? "Ponto onde você desce para trocar" : "Ponto onde você desce"}
        <select className={campo} value={descida} onChange={(e) => setDescida(e.target.value)} disabled={paradasDescida.length === 0}>
          <option value="">Escolha o ponto</option>
          {paradasDescida.map((p, i) => <option key={`${p.stop_id}-${i}`} value={p.stop_id}>{p.nome}</option>)}
        </select>
      </label>

      {comTroca ? (
        <TrechoTroca inicial={inicial?.baldeacao ?? undefined} linhas={linhas} desceEm={destino?.nome} onMudar={setTroca} onRemover={() => { setComTroca(false); setTroca(undefined); }} />
      ) : (
        <button type="button" onClick={() => setComTroca(true)} className="flex min-h-11 items-center gap-2 justify-self-start font-medium text-azul-rio sm:col-span-2">
          <Plus size={18} strokeWidth={1.5} aria-hidden="true" /> Fazer baldeação (pego um segundo ônibus)
        </button>
      )}

      <fieldset className="border-t-2 border-dashed border-azul-rio/25 pt-5 sm:col-span-2">
        <legend className="sr-only">Aviso por e-mail</legend>
        <label className="flex min-h-10 items-center gap-3 font-medium">
          <input type="checkbox" checked={avisar} onChange={(e) => setAvisar(e.target.checked)} className="size-6 shrink-0 accent-azul-rio" />
          Me avisar por e-mail na hora de sair
        </label>
        {avisar && (
          <div className="mt-2">
            <p className="text-sm" id="marcos-ajuda">Avisar quando faltar:</p>
            <div className="mt-1 flex flex-wrap gap-2" role="group" aria-describedby="marcos-ajuda">
              {MARCOS.map((m) => (
                <button key={m} type="button" aria-pressed={marcos.includes(m)} onClick={() => setMarcos(alternar(marcos, m))} className={chip(marcos.includes(m))}>
                  {m === 0 ? "Hora de sair" : `${m} min`}
                </button>
              ))}
            </div>
            <p className="mt-2 text-xs text-cinza-texto">O cálculo usa a previsão do ônibus no seu ponto, menos o tempo até o ponto e 1 minuto de folga. O e-mail vai para o endereço do seu login, só nos dias marcados, perto do horário.</p>
          </div>
        )}
      </fieldset>

      {erro && <Mensagem tom="erro" compacta className="sm:col-span-2">{erro}</Mensagem>}
      <div className="flex flex-wrap gap-2 sm:col-span-2">
        <Botao type="submit" variante="principal" tamanho="m" disabled={enviando}>{enviando ? <Girando /> : <Save size={18} strokeWidth={1.5} aria-hidden="true" />} Salvar trajeto</Botao>
        <Botao tamanho="m" onClick={onCancelar} disabled={enviando}>Cancelar</Botao>
      </div>
    </form>
  );
}
