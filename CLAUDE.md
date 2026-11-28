# CLAUDE.md: regras do projeto

Leia este arquivo inteiro antes de mexer em qualquer coisa. Ele vale para pessoas e para o Claude.

## Antes de começar qualquer sessão

1. Se existir `.memoria-pull.md` na raiz, siga a seção "Memória do projeto depois do pull" de [docs/gitflow.md](docs/gitflow.md): leia o arquivo e os `.md` de regra que ele lista, atualize a memória do projeto, conte à pessoa o que mudou e apague o arquivo.
2. Se o hook ainda não estiver ligado neste clone (`git config core.hooksPath` não devolve `.githooks`), peça à pessoa para rodar `git config core.hooksPath .githooks`.
3. Na primeira tarefa, leia o [resumo do desafio](docs/desafio/resumo.md).

## O que é este projeto

**Monitor Inteligente da Mobilidade**, feito no Builders Day Rio (28/11/2026, trilha Prefeitura do Rio).

Responde em tempo real (ou em replay com horário simulado visível):

1. **Quando o próximo ônibus chega** a um ponto (previsão de chegada).
2. **O que saiu do planejado** (detector de eventos: atraso, viagem que não saiu, desvio, comboio, buraco de intervalo).
3. **O que vale avisar ao passageiro** (agente de triagem com um modelo **diferente** do detector, e um operador humano que aceita, rejeita ou ajusta, com a decisão registrada).

**Escopo e ordem:** primeiro a parte obrigatória do case (níveis 1 a 3 e entregas). Os extras (acessibilidade com o produto falando, agenda com notificação, rotas alternativas) vêm depois e só quando o Gabriel pedir. Veja [docs/escopo.md](docs/escopo.md).

**Acessibilidade:** o básico (HTML semântico, botão "Ouvir", contraste) já entra na tela do passageiro desde o começo. Regras em [docs/acessibilidade.md](docs/acessibilidade.md).

**Contexto completo do desafio** (enunciado, regras do evento, rubrica, dados, formatos de entrega): [docs/desafio/](docs/desafio/README.md). Os arquivos oficiais ali valem mais que a memória de qualquer pessoa ou do Claude. Fonte dos dados: SMTR, Prefeitura do Rio de Janeiro.

## Regras do evento (quebrar qualquer uma desclassifica)

- Repositório público e primeiro commit **depois das 10h de 28/11/2026**.
- **Deploy público obrigatório.** Só localhost não vale.
- **Nada de resultado fixo no código fingindo ser ao vivo.** Se for replay, a tela mostra o horário simulado.
- **Proibido** tentar descobrir as datas reais dos casos ou baixar da API as chegadas dos casos.
- Prazo: **17h30** (hora do Rio).

## Stack

Aprovada pelo Gabriel em 28/11/2026 (D-001 em [docs/decisoes.md](docs/decisoes.md)):

- **frontend/**: Next.js (TypeScript), site estático no **Render**: https://builders-day.onrender.com (D-011). A Vercel ficou só de reserva.
- **backend/**: Python 3.12 + FastAPI, deploy no Railway.
- **Banco**: Supabase (Postgres) para eventos, decisões e login do operador.
- **Detector**: regras em Python. **Triagem**: Claude ou Gemini, por `LLM_PROVIDER` (D-014). São modelos diferentes, como o desafio exige.

Trocar qualquer peça desta lista é mudança de regra: pergunte ao Gabriel antes.

## Estrutura

```
frontend/   interface web (passageiro e operador)
backend/    API, previsão, detector, triagem
docs/       regras, decisões e contexto do desafio
.githooks/  hooks do Git versionados (memória depois do pull)
data/       dados grandes, fora do Git
```

Detalhes em [docs/estrutura-de-pastas.md](docs/estrutura-de-pastas.md).

## Documentos de regras

| Arquivo | Sobre o quê |
| --- | --- |
| [docs/escopo.md](docs/escopo.md) | O que fazemos e em que ordem: obrigatório primeiro, extras depois |
| [docs/processo.md](docs/processo.md) | Como decidimos, como uma regra nasce e como muda |
| [docs/gitflow.md](docs/gitflow.md) | Branches, commits, PRs e memória depois do pull |
| [docs/quadro.md](docs/quadro.md) | Quem está fazendo o quê: uma pessoa por área |
| [docs/boas-praticas.md](docs/boas-praticas.md) | Como escrever código aqui |
| [docs/estrutura-de-pastas.md](docs/estrutura-de-pastas.md) | Onde cada coisa fica |
| [docs/seguranca-lgpd.md](docs/seguranca-lgpd.md) | Segredos, guards nos endpoints, dados pessoais |
| [docs/acessibilidade.md](docs/acessibilidade.md) | Uso por pessoas cegas ou com baixa visão, leitura em voz |
| [docs/frontend/](docs/frontend/README.md) | Guia do frontend: identidade visual, responsivo, componentes, axios, segurança, checklist de PR |
| [docs/demo.md](docs/demo.md) | Roteiro da demo de 3 minutos: fala, cliques, plano B, checklist e perguntas dos jurados |
| [docs/testes.md](docs/testes.md) | Como rodar os testes do backend (um comando) e o que cada arquivo cobre |
| [docs/decisoes.md](docs/decisoes.md) | Registro das decisões grandes (stack, arquitetura) |
| [docs/desafio/](docs/desafio/README.md) | Contexto completo do problema e das regras do evento |

## As quatro regras de ouro do processo

1. **Decisão grande de arquitetura passa pelo Gabriel antes.** (stack, banco, nuvem, novo serviço, nova dependência pesada, mudança no formato dos dados)
2. **Regra nova é registrada** no `.md` certo, no mesmo commit que a introduz.
3. **Mudar uma regra que já existe exige perguntar ao Gabriel antes.** Não edite a regra por conta própria, nem "só um pouquinho".
4. **Memória da IA é compartilhada pelos docs.** Tudo o que o Claude de qualquer pessoa salvar na memória do projeto também vai para o `.md` certo em `docs/`, no mesmo PR. O que só está na memória de uma máquina não existe para o resto do time.

Mais detalhes em [docs/processo.md](docs/processo.md).

## Qualidade do código

**Reuse antes de criar.** Antes de escrever um componente, procure em `frontend/components/` e na tela atual um que já sirva ou que fique bom com uma prop nova. Antes de criar um endpoint, procure em `backend/app/routes/` e em `frontend/lib/api.ts` um que já faça isso ou que possa ser levemente adaptado. Como procurar: [docs/boas-praticas.md](docs/boas-praticas.md#reusar-antes-de-criar).

## Git

Siga sempre o [docs/gitflow.md](docs/gitflow.md). O essencial:

- Antes de criar uma branch, procure PRs, branches e o [quadro](docs/quadro.md) da mesma área. Se alguém já está fazendo, combine em vez de duplicar.
- Nunca trabalhe nem faça commit direto na `main`. Cada tarefa vira uma branch (`feat/`, `fix/`, `docs/`, `chore/`) que entra por PR. Quem abriu o PR pode fazer o merge.
- Commit e push só quando a pessoa pedir. Depois de abrir o PR, o Claude **faz o merge sozinho** (squash), sem esperar pedido, assim que confere o diff e vê que nada quebrou. Exceção: PR que precisa da aprovação do Gabriel (ver [docs/gitflow.md](docs/gitflow.md)).
- **Deploy do frontend:** o Render publica sozinho cada merge na `main` ([docs/deploy-render.md](docs/deploy-render.md)). Confira o site depois do merge. Não rode mais `vercel --prod`.
- Nunca commitar `.env`, chaves, tokens ou arquivos de `data/`.
- Mensagens de commit em português, curtas: `previsão: usa tempo típico por trecho`.
