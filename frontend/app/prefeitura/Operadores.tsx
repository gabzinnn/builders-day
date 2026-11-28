"use client";

import { User, UserPlus } from "lucide-react";
import { useEffect, useState } from "react";
import { Botao } from "@/components/Botao";
import { Carregando, Girando } from "@/components/Girando";
import { Mensagem } from "@/components/Mensagem";
import { CampoEmail, CampoLogin, CampoSenha } from "@/components/PainelLogin";
import { admin, type Operador } from "@/lib/api";

// Só a Prefeitura cria contas de operador (o backend usa a service role do Supabase; a senha nunca é gravada aqui).
// O operador recebe o e-mail e a senha por fora e entra em /operador/login.
export function Operadores() {
  const [lista, setLista] = useState<Operador[]>();
  const [erroLista, setErroLista] = useState<string>();
  const [enviando, setEnviando] = useState(false);
  const [erro, setErro] = useState<string>();
  const [criado, setCriado] = useState<Operador>();

  useEffect(() => {
    admin.operadores().then(setLista).catch((e) => setErroLista((e as { mensagem?: string }).mensagem ?? "Não foi possível carregar os operadores."));
  }, []);

  async function criar(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const form = e.currentTarget, d = new FormData(form);
    setEnviando(true); setErro(undefined); setCriado(undefined);
    try {
      const novo = await admin.criarOperador({ nome: String(d.get("nome")).trim(), email: String(d.get("email")).trim(), senha: String(d.get("senha")) });
      setCriado(novo); setLista((l) => [novo, ...(l ?? [])]); form.reset();
    } catch (falha) {
      setErro((falha as { mensagem?: string }).mensagem ?? "Não foi possível criar a conta agora.");
    } finally {
      setEnviando(false);
    }
  }

  return (
    <div className="grid gap-8 lg:grid-cols-[1fr_1fr]">
      <section aria-labelledby="titulo-novo-operador">
        <h2 id="titulo-novo-operador" className="text-lg font-semibold">Cadastrar operador</h2>
        <p className="mt-1 max-w-prose text-sm text-cinza-texto">
          O operador do ônibus entra na Área do operador para tirar um ônibus de circulação e dizer o motivo, que chega ao passageiro.
          Passe o e-mail e a senha para a pessoa por um canal seguro.
        </p>
        <form onSubmit={criar} className="mt-4 grid max-w-md gap-4">
          <CampoLogin rotulo="Nome" Icone={User} name="nome" required minLength={2} maxLength={60} autoComplete="off" placeholder="Nome do operador" />
          <CampoEmail autoComplete="off" />
          <CampoSenha nova autoComplete="new-password" />
          {erro && <Mensagem tom="erro" compacta>{erro}</Mensagem>}
          <div aria-live="polite">{criado && <Mensagem tom="sucesso" compacta>Conta de operador criada para <b>{criado.nome}</b> ({criado.email}).</Mensagem>}</div>
          <Botao type="submit" variante="principal" tamanho="m" disabled={enviando} className="justify-self-start">
            {enviando ? <Girando /> : <UserPlus size={18} strokeWidth={1.5} aria-hidden="true" />} Criar conta de operador
          </Botao>
        </form>
      </section>

      <section aria-labelledby="titulo-operadores">
        <h2 id="titulo-operadores" className="text-lg font-semibold">Operadores cadastrados</h2>
        {erroLista && <Mensagem tom="erro" compacta className="mt-3">{erroLista}</Mensagem>}
        {!lista && !erroLista && <Carregando className="mt-3">Carregando os operadores</Carregando>}
        {lista && lista.length === 0 && <p className="mt-3 text-sm text-cinza-texto">Nenhum operador cadastrado ainda.</p>}
        {lista && lista.length > 0 && (
          <ul className="mt-3 divide-y divide-linha border-y border-linha">
            {lista.map((o) => (
              <li key={o.id} className="flex flex-wrap items-baseline justify-between gap-x-4 py-3 text-sm">
                <span className="font-medium">{o.nome || "Sem nome"}</span>
                <span className="text-cinza-texto">{o.email}</span>
              </li>
            ))}
          </ul>
        )}
      </section>
    </div>
  );
}
