"use client";

import type { Session } from "@supabase/supabase-js";
import { Carregando, Girando } from "@/components/Girando";
import { CalendarClock, LogOut, Mail, Pencil, Plus, Trash2 } from "lucide-react";
import { useRouter } from "next/navigation";
import { useCallback, useEffect, useState } from "react";
import { Atualizado } from "@/components/Atualizado";
import { Botao } from "@/components/Botao";
import { CabecalhoDaTela } from "@/components/CabecalhoDaTela";
import { Mensagem } from "@/components/Mensagem";
import { RelogioSimulado } from "@/components/RelogioSimulado";
import { Segmentado } from "@/components/Segmentado";
import { SeloLinha } from "@/components/SeloLinha";
import { apagarConta, buscarConta, buscarQuandoSair, consentir, salvarRotinas, testarAviso, type Agora, type Conta, type Modo, type Rotina } from "@/lib/api";
import { PREVIEW } from "@/lib/preview";
import { useRelogioSimulado } from "@/lib/relogio";
import { exigirSessao, marcarSaidaVoluntaria } from "@/lib/sessao";
import { supabase } from "@/lib/supabase";
import { cpfMascarado } from "@/lib/validar";
import { CartaoSair } from "./CartaoSair";
import { CalendarioSemana } from "./CalendarioSemana";
import { Consentimento } from "./Consentimento";
import { DIAS, EditorRotina } from "./EditorRotina";

const ATUALIZA_MS = 30_000;
const MODOS = [{ id: "aovivo", nome: "Ao vivo" }, { id: "replay", nome: "Replay" }] as const;
const falha = (e: unknown, padrao: string) => (e as { mensagem?: string }).mensagem ?? padrao;

// Minha rotina: os ônibus que a pessoa pega em cada dia, quando sair de casa e o aviso por e-mail. Conta opcional.
export default function MinhaRotina() {
  const router = useRouter();
  const [sessao, setSessao] = useState<Session | null | undefined>(PREVIEW || !supabase ? null : undefined);
  const [conta, setConta] = useState<Conta | null>();
  const [erro, setErro] = useState<string>();
  const [modo, setModo] = useState<Modo>("aovivo");
  const [agora, setAgora] = useState<Agora>();
  const [erroAgora, setErroAgora] = useState<string>();
  const [atualizadoEm, setAtualizadoEm] = useState<number>();
  const [carregando, setCarregando] = useState(false);
  const [editando, setEditando] = useState<number | "nova" | null>(null);
  const [teste, setTeste] = useState<{ i: number; tom: "sucesso" | "erro"; texto: string }>();
  const [testando, setTestando] = useState<number>();
  const [confirmarApagar, setConfirmarApagar] = useState(false);
  const relogio = useRelogioSimulado(agora?.agora);
  const logado = PREVIEW || !!sessao;

  useEffect(() => {
    if (PREVIEW || !supabase) return;
    exigirSessao().then((s) => { if (s) setSessao(s); });   // sem sessão: vai ao login com o aviso e a volta (lib/sessao.ts)
  }, []);

  useEffect(() => {
    if (!logado) return;
    buscarConta().then((c) => { setConta(c); setErro(undefined); }).catch((e) => setErro(falha(e, "Não deu para abrir a sua agenda agora.")));
  }, [logado, sessao?.user.id]);

  const carregarAgora = useCallback(() => {
    return buscarQuandoSair(modo).then((a) => { setAgora(a); setErroAgora(undefined); setAtualizadoEm(Date.now()); })
      .catch((e) => setErroAgora(falha(e, "Não deu para calcular agora.")))
      .finally(() => setCarregando(false));
  }, [modo]);

  const temRotinas = !!conta?.rotinas.length;
  useEffect(() => {
    if (!temRotinas) return;
    carregarAgora();
    const id = setInterval(carregarAgora, ATUALIZA_MS);
    return () => clearInterval(id);
  }, [temRotinas, carregarAgora, conta]);

  async function salvar(rotinas: Rotina[]) {
    const nova = await salvarRotinas(rotinas);
    setConta({ ...nova, rotinas: [...nova.rotinas] });
    setEditando(null); setTeste(undefined);
  }

  async function testar(i: number) {
    setTestando(i); setTeste(undefined);
    try {
      const r = await testarAviso(i, modo);
      setTeste({ i, tom: "sucesso", texto: `E-mail de teste enviado para ${sessao?.user.email ?? "o seu e-mail"}. ${r.frase}` });
    } catch (e) {
      setTeste({ i, tom: "erro", texto: falha(e, "Não deu para enviar o e-mail agora.") });
    } finally {
      setTestando(undefined);
    }
  }

  async function sair() { marcarSaidaVoluntaria(); await supabase?.auth.signOut(); router.push("/"); }

  async function apagarTudo() {
    try { await apagarConta(); await sair(); }
    catch (e) { setErro(falha(e, "Não deu para apagar a conta agora. Tente de novo.")); }
  }

  const rotinas = conta?.rotinas ?? [];
  const nome = typeof sessao?.user.user_metadata?.nome === "string" ? sessao.user.user_metadata.nome : undefined;
  const cpf = typeof sessao?.user.user_metadata?.cpf === "string" ? cpfMascarado(sessao.user.user_metadata.cpf) : "";

  return (
    <div className="mx-auto grid w-full max-w-3xl gap-6">
      <CabecalhoDaTela estreito
        selo={<><CalendarClock size={16} strokeWidth={1.5} aria-hidden="true" /> {nome ? `Olá, ${nome.split(" ")[0]}` : "Minha rotina"}</>}
        titulo="Hora de sair de casa"
        descricao="Anote os ônibus que você pega em cada dia. A gente diz quando sair para chegar a tempo no ponto e avisa por e-mail.">
        {logado && temRotinas && (
          <>
            <RelogioSimulado ms={relogio} modo={agora?.modo} escuro />
            <Segmentado rotulo="Fonte dos dados" escuro opcoes={MODOS} valor={modo} onMudar={setModo} />
          </>
        )}
      </CabecalhoDaTela>

      {erro && <Mensagem tom="erro">{erro}</Mensagem>}
      {sessao === undefined && <Carregando>Verificando a sua conta</Carregando>}
      {sessao === null && !PREVIEW && <Mensagem tom="atencao" titulo="As contas ainda não estão ligadas neste ambiente.">O login dos passageiros não está configurado aqui.</Mensagem>}
      {logado && conta === undefined && !erro && <Carregando>Abrindo a sua agenda</Carregando>}
      {logado && conta === null && <Consentimento onAceitar={async () => setConta(await consentir())} onSair={sair} />}

      {logado && conta && (
        <>
          {agora && !agora.avisos_por_email && (
            <Mensagem tom="atencao" titulo="O aviso por e-mail ainda não está ligado no servidor.">
              A agenda e o &quot;saia em N minutos&quot; funcionam. Os e-mails começam assim que o envio for configurado.
            </Mensagem>
          )}
          {modo === "replay" && (
            <Mensagem tom="info" compacta>Replay: a previsão é de um sábado gravado, com horário simulado. Os e-mails de verdade só saem no ao vivo.</Mensagem>
          )}

          {temRotinas && (
            <section aria-labelledby="titulo-agora" className="grid gap-3">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <h2 id="titulo-agora" className="text-lg font-semibold">Agora</h2>
                <Atualizado quando={atualizadoEm} carregando={carregando} onAtualizar={() => { setCarregando(true); carregarAgora(); }} />
              </div>
              {erroAgora && <Mensagem tom="erro" compacta>{erroAgora}</Mensagem>}
              {!agora && !erroAgora && <Carregando>Calculando quando sair</Carregando>}
              {agora && <ul className="grid gap-4" aria-live="polite">{agora.rotinas.map((r, i) => <CartaoSair key={`${r.nome}-${i}`} item={r} />)}</ul>}
            </section>
          )}

          {rotinas.length > 0 && <CalendarioSemana rotinas={rotinas} hoje={agora?.modo === "aovivo" ? agora.hoje : undefined} />}

          <section aria-labelledby="titulo-trajetos" className="grid gap-3">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h2 id="titulo-trajetos" className="text-lg font-semibold">Meus trajetos {rotinas.length > 0 && <span className="font-mono text-base text-cinza-texto">({rotinas.length} de 10)</span>}</h2>
              {editando === null && rotinas.length < 10 && (
                <Botao variante="principal" onClick={() => setEditando("nova")}><Plus size={16} strokeWidth={1.5} aria-hidden="true" /> Novo trajeto</Botao>
              )}
            </div>

            {editando === "nova" && <EditorRotina modo={modo} onSalvar={(r) => salvar([...rotinas, r])} onCancelar={() => setEditando(null)} />}

            {rotinas.length === 0 && editando === null && (
              <div className="border-l-4 border-amarelo-sol py-2 pl-6">
                <p className="text-lg font-semibold">Sua agenda está vazia</p>
                <p className="mt-1 text-cinza-texto">Adicione o ônibus que você pega, por exemplo: segunda a sexta, 7h30, linha 371 no ponto da sua rua.</p>
                <Botao variante="principal" tamanho="m" className="mt-4" onClick={() => setEditando("nova")}><Plus size={18} strokeWidth={1.5} aria-hidden="true" /> Adicionar trajeto</Botao>
              </div>
            )}

            <ul className="grid gap-3">
              {rotinas.map((r, i) => editando === i ? (
                <li key={i}><EditorRotina inicial={r} modo={modo} onSalvar={(nova) => salvar(rotinas.map((x, j) => (j === i ? nova : x)))} onCancelar={() => setEditando(null)} /></li>
              ) : (
                <li key={i} className="surge border-b-2 border-dashed border-azul-rio/25 py-6">
                  <div className="flex flex-wrap items-center gap-2">
                    {r.linha && <SeloLinha linha={r.linha} />}
                    <h3 className="font-semibold">{r.nome}</h3>
                    <span className="font-mono text-cinza-texto">{r.hora}</span>
                  </div>
                  <p className="mt-2 text-sm">De <b>{r.origem.nome}</b> até <b>{r.destino.nome}</b> · {r.minutos_ate_o_ponto} min de casa até o ponto</p>
                  <ul className="mt-2 flex flex-wrap gap-1" aria-label="Dias">
                    {DIAS.map((d) => (
                      <li key={d.id} className={`rounded-p px-2 py-0.5 text-xs font-semibold ${r.dias.includes(d.id) ? "bg-azul-rio text-white" : "bg-nevoa text-cinza-texto line-through"}`}>
                        <span aria-hidden="true">{d.curto}</span><span className="sr-only">{d.nome}{r.dias.includes(d.id) ? "" : ": não"}</span>
                      </li>
                    ))}
                  </ul>
                  <p className="mt-2 flex items-center gap-2 text-sm text-cinza-texto">
                    <Mail size={16} strokeWidth={1.5} aria-hidden="true" />
                    {r.avisar !== false ? `Aviso por e-mail quando faltar ${(r.avisos_min ?? [5, 3]).map((m) => (m === 0 ? "a hora de sair" : `${m} min`)).join(", ")}` : "Sem aviso por e-mail"}
                  </p>
                  {teste?.i === i && <Mensagem tom={teste.tom} compacta className="mt-3">{teste.texto}</Mensagem>}
                  <div className="mt-3 flex flex-wrap gap-2">
                    <Botao onClick={() => setEditando(i)} disabled={editando !== null}><Pencil size={16} strokeWidth={1.5} aria-hidden="true" /> Editar</Botao>
                    <Botao onClick={() => testar(i)} disabled={testando !== undefined}><Mail size={16} strokeWidth={1.5} aria-hidden="true" /> {testando === i && <Girando />} Testar o e-mail agora</Botao>
                    <Botao variante="perigo" onClick={() => salvar(rotinas.filter((_, j) => j !== i)).catch((e) => setErro(falha(e, "Não deu para remover agora.")))} disabled={editando !== null}>
                      <Trash2 size={16} strokeWidth={1.5} aria-hidden="true" /> Remover
                    </Botao>
                  </div>
                </li>
              ))}
            </ul>
          </section>

          <section aria-labelledby="titulo-conta" className="pt-2">
            <h2 id="titulo-conta" className="font-semibold">Sua conta</h2>
            <p className="mt-1 text-sm text-cinza-texto">
              {sessao?.user.email ? <>Entrou como <b className="text-azul-noite">{nome ? `${nome} · ` : ""}{sessao.user.email}</b>{cpf && <> · CPF <span className="font-mono">{cpf}</span></>}. </> : null}
              Guardamos só os seus trajetos e as escolhas de aviso. Apagar a conta apaga tudo, inclusive o login, sem volta.
            </p>
            <div className="mt-3 flex flex-wrap gap-2">
              <Botao onClick={sair}><LogOut size={16} strokeWidth={1.5} aria-hidden="true" /> Sair</Botao>
              {confirmarApagar ? (
                <>
                  <Botao variante="perigo" onClick={apagarTudo}><Trash2 size={16} strokeWidth={1.5} aria-hidden="true" /> Sim, apagar tudo</Botao>
                  <Botao onClick={() => setConfirmarApagar(false)}>Cancelar</Botao>
                </>
              ) : (
                <Botao variante="perigo" onClick={() => setConfirmarApagar(true)}><Trash2 size={16} strokeWidth={1.5} aria-hidden="true" /> Apagar minha conta</Botao>
              )}
            </div>
          </section>
        </>
      )}
    </div>
  );
}
