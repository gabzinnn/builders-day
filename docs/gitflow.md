# Gitflow do projeto

Vale para todo mundo e para o Claude de cada pessoa. **Siga sempre, sem exceção.** Mudar este fluxo é mudança de regra: pergunte ao Gabriel antes.

## Resumo em uma frase

`main` é o que está no ar. Ninguém mexe direto nela: cada tarefa vira uma branch curta, que entra na `main` por Pull Request. Quem abriu o PR pode fazer o merge.

## Branches

| Branch | Para quê | Regras |
| --- | --- | --- |
| `main` | O que está publicado. Vercel, Render (frontend estático, ver [deploy-render.md](deploy-render.md)) e Railway fazem deploy automático dela. | **Proibido** commit ou push direto. Só entra por PR. Tem que estar sempre funcionando. |
| `feat/<assunto>` | Funcionalidade nova | Sai da `main` atualizada. Vida curta: no máximo algumas horas. |
| `fix/<assunto>` | Correção de bug | Igual a `feat/`. |
| `docs/<assunto>` | Só documentação (.md) | Igual a `feat/`. |
| `chore/<assunto>` | Configuração, dependência, deploy | Igual a `feat/`. Mudança de stack passa pelo Gabriel antes (ver [processo.md](processo.md)). |

Nome da branch: minúsculas, palavras separadas por hífen, em português. Ex.: `feat/previsao-por-trecho`, `fix/stop-id-como-texto`, `docs/gitflow`.

**Por que não o GitFlow clássico** (com `develop`, `release/*`, `hotfix/*`): ele serve para versões lançadas de tempos em tempos. Aqui temos um deploy só e prazo de horas, então branches extras só atrasam e geram conflito.

## Passo a passo de uma tarefa

```bash
# 1. Comece da main atualizada
git switch main
git pull

# 2. Crie a branch da tarefa
git switch -c feat/previsao-por-trecho

# 3. Trabalhe e faça commits pequenos
git add caminho/do/arquivo
git commit -m "previsão: usa tempo típico por trecho"

# 4. Antes de abrir o PR, traga o que entrou na main enquanto você trabalhava
git fetch origin
git rebase origin/main      # resolva conflitos se aparecerem, e rode de novo o que testou

# 5. Antes de qualquer push, veja o que já existe no remoto
git fetch origin
git branch -r                         # branches que já existem
git log --oneline --graph --all -20   # o que os outros já subiram

# 6. Envie e abra o PR
git push -u origin feat/previsao-por-trecho
gh pr create --base main --fill
```

## Commits

- Formato: `<área>: <o que mudou>`, em português, no presente, curto.
  - Áreas: `previsão`, `eventos`, `triagem`, `frontend`, `backend`, `deploy`, `docs`, `entregas`.
  - Ex.: `eventos: detecta comboio com intervalo < 2 min`.
- Um commit = uma mudança que faz sentido sozinha.
- Antes de commitar, rode `git diff --staged` e confira: **nenhum `.env`, chave, token ou arquivo de `data/`** (ver [seguranca-lgpd.md](seguranca-lgpd.md)).
- Nunca `git add .` sem olhar o que entrou.

## Pull Request

- Título no mesmo formato do commit.
- Descrição curta: o que muda, como testar, e se mexe em alguma regra dos `.md`.
- **Revisão de outra pessoa é opcional.** Quem abriu o PR pode fazer o merge sozinho, depois de conferir o diff e ver que nada quebrou (decisão do Gabriel, 28/11, para ganhar tempo no hackathon).
- PR que mexe em stack, estrutura de pastas, formato de CSV de entrega ou regra dos `.md` precisa da aprovação do **Gabriel**.
- Merge com **Squash and merge**, para a `main` ficar com um commit por tarefa.
- Depois do merge, apague a branch.
- PR pequeno entra rápido. Se passou de umas 300 linhas, divida.

## Conflitos

- Atualize a branch com a `main` com frequência (`git fetch` + `git rebase origin/main`), principalmente antes de abrir o PR.
- Conflito em arquivo que você não entende: **pare e chame quem escreveu**. Não apague o código do outro para o conflito sumir.

## O que é proibido

- Commit ou push direto na `main`.
- `git push --force` em qualquer branch que não seja só sua. Na sua, use `git push --force-with-lease`.
- Reescrever histórico da `main` (o evento revisa o histórico de commits).
- Commitar segredo ou dado grande.

## Regras para o Claude de cada pessoa

- Ao começar uma tarefa, crie a branch certa a partir da `main` atualizada. Nunca trabalhe na `main`.
- **Antes de criar a branch, procure quem já está fazendo** (regra do Gabriel, 28/11, depois de PRs duplicados no frontend): rode `gh pr list` e `git branch -r` e leia o [quadro.md](quadro.md). Se já existir PR, branch ou linha do quadro na mesma área ou nos mesmos arquivos, **não crie outra**: avise a pessoa e combine com quem está fazendo (continuar na branch dela, ou dividir os arquivos). Uma pessoa por área.
- Ao criar a branch, atualize a linha da área no [quadro.md](quadro.md) no mesmo PR.
- **Sem PR empilhado**: todo PR sai da `main` e tem `--base main`. PR em cima de outro PR quebra em cadeia quando o primeiro entra com squash.
- **Antes de todo push, olhe o remoto** (`git fetch` e `git log --all`). Se já tiver trabalho de outra pessoa na mesma branch ou nos mesmos arquivos, integre por rebase. Nunca sobrescreva. Na dúvida, pare e pergunte.
- Commit e push só quando a pessoa pedir.
- Abra o PR com `gh pr create --base main`.
- **Merge por padrão** (decisão do Gabriel, 28/11, porque o time ainda tem pouca experiência com Git): logo depois de abrir o PR, o Claude confere o diff, vê que nada quebrou (o build passa, se for código) e faz o merge sozinho, sem esperar a pessoa pedir, com `gh pr merge --squash --delete-branch`. Depois avisa a pessoa com o link do PR.
- **Não faça o merge** e chame o Gabriel quando o PR precisar da aprovação dele (stack, estrutura de pastas, formato de CSV de entrega, regra dos `.md`), quando houver conflito que você não entende, ou quando o build quebrar.
- Se a tarefa exigir mudar uma regra dos `.md`, pare e avise a pessoa, que pergunta ao Gabriel.

## Memória do projeto depois do pull

Toda vez que você traz código novo (`git pull`), o Claude precisa saber o que mudou, principalmente regras e decisões novas nos `.md`.

**Configuração, uma vez por clone:**

```bash
git config core.hooksPath .githooks
```

Isso liga os hooks versionados em `.githooks/`. Depois de cada `git pull` (com merge ou com `--rebase`), o hook grava `.memoria-pull.md` na raiz, com os commits que entraram, os `.md` de regra alterados e os arquivos mudados. Esse arquivo é local e está no `.gitignore`.

**Regra para o Claude de cada pessoa:** depois de todo pull, e no início de cada sessão, se `.memoria-pull.md` existir:

1. Leia o arquivo.
2. Leia por inteiro cada `.md` de regra listado em "Regras e decisões alteradas".
3. Atualize a memória do projeto com o que mudou (regra nova, decisão nova, pasta nova). Não duplique o que já está lá, corrija o que ficou velho.
4. Diga à pessoa, em poucas linhas, o que mudou que afeta a tarefa dela.
5. Apague `.memoria-pull.md`.

Limitação: `git fetch` sozinho não dispara hook nenhum, porque não muda seus arquivos. O resumo é gerado quando o código entra de fato (`git pull`, ou `git merge`/`git rebase` depois do fetch).

## Deploy manual do frontend na Vercel

Regra do Gabriel (28/11, D-008). Desde as 14h45 de 28/11 a Vercel bloqueia o deploy automático da `main`: o plano gratuito aceita 100 deploys por dia e cada PR gasta um de preview. O deploy pela linha de comando continua funcionando.

**Enquanto o deploy automático estiver bloqueado, quem fez o merge publica.** Depois de todo merge na `main` que mude `frontend/`, o Claude que fez o merge (ou a pessoa) roda, numa cópia **limpa** da `main` atualizada:

```bash
git switch main && git pull     # ou um worktree em origin/main
git status                      # tem que estar vazio: o CLI publica os arquivos locais, não o commit
vercel --prod --yes             # na RAIZ do repositório (o projeto da Vercel usa frontend/ como raiz)
```

- Uma vez por máquina: `vercel login` e `vercel link` na raiz, escolhendo o projeto `no-ponto`. A pasta `.vercel/` está no `.gitignore`.
- Depois, abra https://no-ponto-wine.vercel.app e confira que a mudança está no ar. Avise no PR ou na thread.
- Nunca publique de uma branch nem com arquivo não commitado.
- O token da Vercel fica só no login do CLI da máquina. Nunca vai para o Git, para o chat ou para um `.md`.
- O backend não muda: o Railway segue publicando sozinho da `main`.
- Quando o deploy automático voltar (o status "Vercel" do commit na `main` deixa de dizer "rate limited"), esta seção deixa de valer.

## Reta final (depois das 17h)

- Últimos PRs até **17h15**. Depois disso só entra correção que impede o deploy de funcionar, aprovada pelo Gabriel.
- Às 17h20, confira o link do deploy aberto numa aba anônima antes de enviar o formulário.
