# Deploy do frontend no Render (site estático)

**Endereço oficial do frontend: https://builders-day.onrender.com** (Gabriel, 28/11/2026). A Vercel parou de vez por causa do limite do plano grátis, e até o `vercel --prod` foi recusado. Ela fica só de reserva: não mande o link da Vercel para ninguém e não entregue com ele. O Render publica sozinho a cada merge na `main`.

**Por quê:** em 28/11/2026 a Vercel bloqueou deploys por 24 h (limite de 100 deploys por dia no plano grátis). O frontend passou a ser exportado como site estático (pasta `frontend/out/`) e publicado no Render. A Vercel continua ligada e volta a funcionar quando o limite zerar. Decisão em [decisoes.md](decisoes.md) (D-011).

## O que mudou no código

- `frontend/next.config.ts`: `output: "export"`, `trailingSlash: true` (cada página vira `pasta/index.html`, que qualquer servidor estático entende) e `images.unoptimized`.
- Saíram `cacheComponents` e `partialPrefetching`: o Next não deixa usar prerender parcial (PPR) junto com export. Todas as páginas já eram de navegador (`"use client"`), então nada muda para quem usa.
- Cadastro de conta: o link de confirmação do e-mail volta para o mesmo site em que a pessoa se cadastrou (`emailRedirectTo` = endereço atual + `/conta/`).

**Regra para páginas novas (inclusive `/prefeitura`):** o site é estático. Não use rota de API do Next (`app/api/.../route.ts`), `middleware`/`proxy`, Server Actions, `cookies()`/`headers()` nem rota dinâmica sem `generateStaticParams`. Parâmetro vai em query string (`?linha=309`) lido no navegador. Tudo que precisa de servidor fica no backend (FastAPI). Teste com `npm run build` dentro de `frontend/`: se quebrar, aparece ali.

## Criar o site no Render (uma vez)

1. Render → **New** → **Static Site** → conectar o repositório `gabzinnn/builders-day`.
2. Campos:
   - **Branch:** `main`
   - **Root Directory:** `frontend`
   - **Build Command:** `npm ci && npm run build`
   - **Publish Directory:** `out`
3. **Environment** (valores no painel do Render, nunca no Git nem no chat). Copie da Vercel (Settings → Environment Variables):
   - `NEXT_PUBLIC_API_URL` = endereço do backend no Railway
   - `NEXT_PUBLIC_SUPABASE_URL`
   - `NEXT_PUBLIC_SUPABASE_ANON_KEY`
   - `NEXT_PUBLIC_CARTO_KEY`
   - **Não** defina `NEXT_PUBLIC_PREVIEW`.
   - Se o build reclamar da versão do Node, adicione `NODE_VERSION` = `22`.
4. **Create Static Site**. O endereço fica como `https://<nome>.onrender.com`. Cada merge na `main` publica de novo sozinho.

Variável `NEXT_PUBLIC_*` entra no código na hora do build. Mudou uma? Rode **Manual Deploy → Clear build cache & deploy**.

## Liberar o novo endereço

- **Backend (Railway):** na variável `FRONTEND_URL`, acrescente o endereço do Render separado por vírgula, sem barra no fim. Ex.: `https://no-ponto-wine.vercel.app,https://<nome>.onrender.com`. O Railway reinicia o backend (o replay recarrega em ~3 min).
- **Supabase:** Authentication → URL Configuration → **Redirect URLs** → adicionar `https://<nome>.onrender.com/**`. Enquanto a Vercel estiver parada, troque também o **Site URL** para o endereço do Render.

## Conferir

Abrir `/`, `/conta/entrar/` e `/operador/login/` no endereço do Render; ver a previsão carregar (se der erro de CORS no console, falta o `FRONTEND_URL`) e entrar como operador.
