# Segurança, permissões e LGPD no frontend

Resumo do que vale para a tela. A regra completa está em [seguranca-lgpd.md](../seguranca-lgpd.md).

## O frontend nunca é a única barreira

Tudo o que roda no navegador pode ser lido e mudado por quem usa. Esconder um botão ou bloquear uma rota no Next.js é só conforto para o usuário. **Quem barra de verdade é o guard do backend.**

Por isso: **todo endpoint que o frontend consome tem guard e permissão certos no backend.** Antes de usar um endpoint novo, abra a rota em `backend/app/routes/` e confira que ela tem o `Depends(...)` certo de `backend/app/guards.py`:

| O que a tela faz | Guard que o backend precisa ter |
| --- | --- |
| Passageiro consulta previsão ou lista linhas | Rate limit + validação da entrada |
| Operador vê alertas, aceita, rejeita ou ajusta | Login obrigatório (token do Supabase) + rate limit + validação |
| Qualquer coisa que chama a IA (triagem) | Só operador logado. Nunca ligado a um botão público |

Se o guard não estiver lá, **não consuma o endpoint**: avise quem cuida do backend e espere a correção. Endpoint novo nasce protegido; ser público é decidido e escrito.

## 401 e 403

- **401** (não autenticado, ou a sessão expirou): o interceptor tenta renovar a sessão (`refreshSession`) e repete o pedido uma vez; se não der, `lib/sessao.ts` manda para o login **da área em que a pessoa está** (`/operador/login`, `/prefeitura/login` ou `/conta/entrar`) com o aviso "Sua sessão expirou, entre de novo." e `?volta=` com a página de origem.
- O parâmetro `volta` só aceita **caminho interno** (começa com uma única `/`, sem `\`, sem esquema, nunca tela de login): `caminhoSeguro()` em `lib/caminho.ts`, para não virar open redirect. Telas públicas e telas de login nunca redirecionam (sem laço).
- `components/VigiaSessao.tsx` (no layout) confere a sessão ao abrir uma tela protegida e redireciona se ela vencer com a página aberta (`SIGNED_OUT`). O botão Sair chama `marcarSaidaVoluntaria()` antes de `signOut()`, para não mostrar o aviso de sessão expirada.
- Tela nova protegida: adicione o prefixo e o login em `AREAS` (`lib/caminho.ts`) e use `exigirSessao()` ao montar, mostrando "Carregando" até confirmar. Teste da lógica pura: `cd frontend && npm test`.
- **403** (logado, mas sem permissão): mostra "Você não tem permissão para isso." e não tenta de novo.
- A tela do operador confere a sessão ao abrir e manda para o login se não houver. Isso é conforto; o backend confere de novo em toda chamada.

## Nada de segredo no navegador

- Tudo o que vai para o navegador é público, **inclusive `NEXT_PUBLIC_*`**. Aí só entram o endereço da API, a chave pública (anon) do Supabase e a chave de navegador do mapa da CARTO (`NEXT_PUBLIC_CARTO_KEY`, pedida pelo Gabriel em 28/11). Mesmo públicas, ficam só nas variáveis da Vercel, fora do Git.
- `ANTHROPIC_API_KEY` e `SUPABASE_SERVICE_ROLE_KEY` nunca aparecem no frontend nem na Vercel. Só no Railway.
- O token do operador fica com o próprio Supabase Auth. Não copie para outro `localStorage`, cookie, URL ou log.
- Nunca ponha dado na URL além do necessário para a consulta (linha, ponto).

## LGPD

- **Passageiro é anônimo:** a consulta não pede login nem guarda quem consultou. Não adicione analytics que identifique a pessoa sem falar com o Gabriel.
- **Operador:** só o identificador curto (ex.: "Gabriel (time)"). Nada de CPF, e-mail ou telefone na tela ou no registro.
- A tela do operador **avisa** que a decisão e o nome ficam registrados para auditoria.
- Cite a fonte dos dados no rodapé: "SMTR, Prefeitura do Rio de Janeiro".
