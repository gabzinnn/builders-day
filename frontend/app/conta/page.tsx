"use client";

import { Clock, LogOut, Plus, Trash2 } from "lucide-react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { BotaoOuvir } from "@/components/BotaoOuvir";
import { apagarConta, buscarConta, buscarQuandoSair, buscarSentidos, consentir, salvarRotinas, type Conta, type Dia, type Modo, type QuandoSair, type Rotina, type Sentido } from "@/lib/api";
import { supabase } from "@/lib/supabase";

const DIAS: [Dia, string][] = [["seg", "Seg"], ["ter", "Ter"], ["qua", "Qua"], ["qui", "Qui"], ["sex", "Sex"], ["sab", "Sáb"], ["dom", "Dom"]];
const campo = "mt-1 block min-h-12 w-full rounded-p border border-linha bg-white px-3 py-2 text-azul-noite";
const botao = "inline-flex min-h-10 items-center gap-2 rounded-p px-4 py-2 font-medium focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-azul-noite";
const msg = (e: unknown) => (e as { mensagem?: string }).mensagem ?? "Não foi possível fazer isso agora.";

// Minha conta (opcional): consentimento, "quando sair" de cada trajeto salvo (com voz), a rotina e apagar a conta.
export default function MinhaConta() {
  const router = useRouter();
  const [conta, setConta] = useState<Conta | null | undefined>(undefined);   // undefined = carregando; null = sem consentimento
  const [modo, setModo] = useState<Modo>("replay");
  const [agora, setAgora] = useState<QuandoSair[]>();
  const [erro, setErro] = useState<string>();

  const semLogin = !supabase;
  useEffect(() => {
    if (!supabase) return;
    supabase.auth.getSession().then(({ data }) => {
      if (!data.session) return router.replace("/conta/entrar");
      buscarConta().then(setConta).catch((e) => setErro(msg(e)));
    });
  }, [router]);

  const temRotinas = Boolean(conta?.rotinas.length);
  useEffect(() => {
    if (!temRotinas) return;
    let ativo = true;
    const atualizar = () => buscarQuandoSair(modo).then((r) => ativo && setAgora(r.rotinas)).catch((e) => ativo && setErro(msg(e)));
    void atualizar();
    const id = setInterval(atualizar, 30_000);   // o desafio pede atualização a cada ~30 s
    return () => { ativo = false; clearInterval(id); };
  }, [temRotinas, modo, conta]);

  async function salvar(rotinas: Rotina[]) {
    setErro(undefined);
    try { setConta(await salvarRotinas(rotinas)); } catch (e) { setErro(msg(e)); }
  }

  async function apagar() {
    if (!confirm("Apagar a sua conta e todos os trajetos salvos? Não dá para desfazer.")) return;
    try { await apagarConta(); await supabase?.auth.signOut(); router.push("/"); } catch (e) { setErro(msg(e)); }
  }

  async function sair() { await supabase?.auth.signOut(); router.push("/"); }

  if (semLogin) return <p role="alert" className="rounded-cartao bg-critico-fundo p-4 text-critico">As contas ainda não estão configuradas neste ambiente.</p>;
  if (conta === undefined && !erro) return <p className="text-cinza-texto">Carregando a sua conta…</p>;

  return (
    <section className="mx-auto grid max-w-2xl gap-5">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h1 className="text-2xl font-semibold">Minha rotina</h1>
          <p className="mt-1 text-cinza-texto">Salve os trajetos do dia a dia e veja a hora de sair de casa para pegar o ônibus.</p>
        </div>
        <button type="button" onClick={sair} className={`${botao} border border-linha bg-white text-sm hover:bg-nevoa`}><LogOut size={16} strokeWidth={1.5} aria-hidden="true" /> Sair</button>
      </div>
      {erro && <p role="alert" className="rounded-cartao bg-critico-fundo p-4 text-critico">{erro}</p>}

      {conta === null && <Consentimento onAceitar={() => consentir().then(setConta).catch((e) => setErro(msg(e)))} />}

      {conta && (
        <>
          <div className="rounded-cartao border border-linha bg-white p-4">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <h2 className="flex items-center gap-2 text-lg font-semibold"><Clock size={18} strokeWidth={1.5} aria-hidden="true" /> Quando sair</h2>
              <div role="group" aria-label="Fonte dos dados" className="flex gap-1 rounded-p bg-nevoa p-1 text-sm">
                {(["replay", "aovivo"] as Modo[]).map((m) => (
                  <button key={m} type="button" aria-pressed={modo === m} onClick={() => setModo(m)} className={`min-h-9 rounded-p px-3 ${modo === m ? "bg-white font-medium shadow-sm" : "text-cinza-texto"}`}>
                    {m === "replay" ? "Replay (horário simulado)" : "Ao vivo"}
                  </button>
                ))}
              </div>
            </div>
            <div aria-live="polite" className="mt-3 grid gap-3">
              {conta.rotinas.length === 0 && <p className="text-cinza-texto">Você ainda não salvou nenhum trajeto. Adicione o primeiro abaixo.</p>}
              {temRotinas && agora?.map((r) => (
                <div key={r.nome} className="rounded-cartao border border-linha p-4">
                  <div className="flex flex-wrap items-baseline justify-between gap-2">
                    <p className="font-semibold">{r.nome}{!r.hoje && <span className="ml-2 text-sm font-normal text-cinza-texto">(não é dia deste trajeto)</span>}</p>
                    {r.sair_em_min !== undefined && (
                      <p className="text-2xl font-semibold">{r.sair_em_min > 0 ? `Saia em ${r.sair_em_min} min` : r.sair_em_min === 0 ? "Saia agora" : "Perdeu este"}</p>
                    )}
                  </div>
                  <p className="mt-1">{r.frase}</p>
                  {r.depois?.length ? <p className="mt-1 text-sm text-cinza-texto">Depois: {r.depois.map((d) => `${d.servico} em ${d.chega_em_min} min`).join(", ")}.</p> : null}
                  <div className="mt-3"><BotaoOuvir texto={r.frase} /></div>
                </div>
              ))}
            </div>
          </div>

          <Rotinas rotinas={conta.rotinas} onSalvar={salvar} />

          <div className="rounded-cartao border border-critico/30 bg-white p-4">
            <h2 className="font-semibold">Seus dados</h2>
            <p className="mt-1 text-sm text-cinza-texto">
              Guardamos só os trajetos e preferências que você salvou, desde {new Date(conta.consentido_em).toLocaleDateString("pt-BR")}.
              Nada da sua localização. Você pode apagar tudo agora.
            </p>
            <button type="button" onClick={apagar} className={`${botao} mt-3 border border-critico bg-white text-critico hover:bg-critico-fundo`}>
              <Trash2 size={16} strokeWidth={1.5} aria-hidden="true" /> Apagar minha conta
            </button>
          </div>
        </>
      )}
      <p className="text-sm"><Link href="/" className="underline">Voltar para a tela do passageiro</Link></p>
    </section>
  );
}

function Consentimento({ onAceitar }: { onAceitar: () => void }) {
  const [ok, setOk] = useState(false);
  return (
    <div className="rounded-cartao border border-linha bg-white p-5">
      <h2 className="text-lg font-semibold">Antes de salvar, o que guardamos</h2>
      <ul className="mt-2 list-disc pl-5 text-sm">
        <li>Os trajetos que você salvar: ponto de embarque, destino, linha, dias e horário.</li>
        <li>Suas preferências (linhas a evitar, quanto aceita andar).</li>
        <li>Para quê: mostrar a hora de sair de casa e os ônibus desses trajetos.</li>
        <li>Não guardamos sua localização. O e-mail fica só no serviço de login.</li>
        <li>Você pode apagar a conta e tudo o que salvou a qualquer momento.</li>
      </ul>
      <label className="mt-4 flex items-start gap-2 text-sm">
        <input type="checkbox" checked={ok} onChange={(e) => setOk(e.target.checked)} className="mt-1 size-5" />
        Concordo que o No Ponto guarde esses dados para esse uso.
      </label>
      <button type="button" disabled={!ok} onClick={onAceitar} className={`${botao} mt-4 bg-azul-rio text-white hover:bg-azul-noite disabled:opacity-50`}>Concordar e continuar</button>
    </div>
  );
}

function Rotinas({ rotinas, onSalvar }: { rotinas: Rotina[]; onSalvar: (r: Rotina[]) => void }) {
  const [linha, setLinha] = useState("");
  const [sentidos, setSentidos] = useState<Sentido[]>([]);
  const [shape, setShape] = useState("");
  const [origem, setOrigem] = useState("");
  const [destino, setDestino] = useState("");
  const [nome, setNome] = useState("");
  const [dias, setDias] = useState<Dia[]>(["seg", "ter", "qua", "qui", "sex"]);
  const [hora, setHora] = useState("07:30");
  const [anda, setAnda] = useState(5);
  const [erro, setErro] = useState<string>();

  async function carregarLinha() {
    setErro(undefined); setSentidos([]); setShape(""); setOrigem(""); setDestino("");
    try { const s = await buscarSentidos(linha.trim()); setSentidos(s); setShape(s[0]?.shape_id ?? ""); }
    catch { setErro("Não achei essa linha. Confira o número."); }
  }

  const pontos = sentidos.find((s) => s.shape_id === shape)?.pontos ?? [];
  const iOrigem = pontos.findIndex((p) => p.stop_id === origem);

  function adicionar(e: React.FormEvent) {
    e.preventDefault();
    const o = pontos.find((p) => p.stop_id === origem), d = pontos.find((p) => p.stop_id === destino);
    if (!nome.trim() || !o || !d || !dias.length) return setErro("Preencha o nome, a linha, os dois pontos e pelo menos um dia.");
    if (rotinas.length >= 10) return setErro("Você pode salvar até 10 trajetos.");
    onSalvar([...rotinas, { nome: nome.trim(), origem: { stop_id: o.stop_id, nome: o.nome }, destino: { stop_id: d.stop_id, nome: d.nome }, linha: linha.trim(), dias, hora, minutos_ate_o_ponto: anda }]);
    setNome(""); setOrigem(""); setDestino("");
  }

  return (
    <div className="rounded-cartao border border-linha bg-white p-4">
      <h2 className="text-lg font-semibold">Meus trajetos</h2>
      <ul className="mt-2 grid gap-2">
        {rotinas.map((r, i) => (
          <li key={`${r.nome}-${i}`} className="flex flex-wrap items-center justify-between gap-2 rounded-p bg-nevoa p-3 text-sm">
            <span><b>{r.nome}</b>: linha {r.linha}, de {r.origem.nome} até {r.destino.nome}, às {r.hora} ({r.dias.join(", ")})</span>
            <button type="button" onClick={() => onSalvar(rotinas.filter((_, j) => j !== i))} className={`${botao} min-h-9 border border-linha bg-white text-sm`} aria-label={`Remover ${r.nome}`}>
              <Trash2 size={14} strokeWidth={1.5} aria-hidden="true" /> Remover
            </button>
          </li>
        ))}
      </ul>
      <form onSubmit={adicionar} className="mt-4 grid gap-3 border-t border-linha pt-4">
        <h3 className="font-medium">Adicionar trajeto</h3>
        <label className="text-sm font-medium">Nome do trajeto<input value={nome} onChange={(e) => setNome(e.target.value)} maxLength={40} placeholder="Ex.: Ida para o trabalho" className={campo} /></label>
        <div className="flex items-end gap-2">
          <label className="flex-1 text-sm font-medium">Linha<input value={linha} onChange={(e) => setLinha(e.target.value)} placeholder="Ex.: 483" className={campo} /></label>
          <button type="button" onClick={carregarLinha} disabled={!linha.trim()} className={`${botao} min-h-12 border border-azul-rio bg-white text-azul-rio disabled:opacity-50`}>Buscar pontos</button>
        </div>
        {sentidos.length > 1 && (
          <label className="text-sm font-medium">Sentido
            <select value={shape} onChange={(e) => { setShape(e.target.value); setOrigem(""); setDestino(""); }} className={campo}>
              {sentidos.map((s) => <option key={s.shape_id} value={s.shape_id}>Rumo a {s.destino}</option>)}
            </select>
          </label>
        )}
        {pontos.length > 0 && (
          <>
            <label className="text-sm font-medium">Onde você pega o ônibus
              <select value={origem} onChange={(e) => { setOrigem(e.target.value); setDestino(""); }} className={campo}>
                <option value="">Escolha o ponto</option>
                {pontos.map((p) => <option key={p.stop_id} value={p.stop_id}>{p.nome}</option>)}
              </select>
            </label>
            <label className="text-sm font-medium">Onde você desce
              <select value={destino} onChange={(e) => setDestino(e.target.value)} disabled={iOrigem < 0} className={campo}>
                <option value="">Escolha o ponto</option>
                {pontos.slice(iOrigem + 1).map((p) => <option key={p.stop_id} value={p.stop_id}>{p.nome}</option>)}
              </select>
            </label>
          </>
        )}
        <fieldset>
          <legend className="text-sm font-medium">Dias</legend>
          <div className="mt-1 flex flex-wrap gap-2">
            {DIAS.map(([d, rotulo]) => (
              <label key={d} className={`flex min-h-10 items-center gap-1 rounded-p border px-3 text-sm ${dias.includes(d) ? "border-azul-rio bg-azul-claro" : "border-linha"}`}>
                <input type="checkbox" checked={dias.includes(d)} onChange={(e) => setDias(e.target.checked ? [...dias, d] : dias.filter((x) => x !== d))} /> {rotulo}
              </label>
            ))}
          </div>
        </fieldset>
        <div className="grid grid-cols-2 gap-3">
          <label className="text-sm font-medium">Horário que quer pegar<input type="time" value={hora} onChange={(e) => setHora(e.target.value)} required className={campo} /></label>
          <label className="text-sm font-medium">Minutos até o ponto<input type="number" min={0} max={60} value={anda} onChange={(e) => setAnda(Number(e.target.value))} className={campo} /></label>
        </div>
        {erro && <p role="alert" className="rounded-p bg-critico-fundo p-3 text-sm text-critico">{erro}</p>}
        <button type="submit" className={`${botao} justify-center bg-azul-rio text-white hover:bg-azul-noite`}><Plus size={16} strokeWidth={1.5} aria-hidden="true" /> Salvar trajeto</button>
      </form>
    </div>
  );
}
