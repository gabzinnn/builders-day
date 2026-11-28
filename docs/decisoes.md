# Registro de decisões

Toda decisão grande fica aqui, da mais nova para a mais antiga. Formato: data, decisão, motivo, quem aprovou.

## D-002 · Bibliotecas do frontend · 28/11/2026

**Decisão:** Tailwind CSS (v4) para estilo, `lucide-react` para ícones de interface, `axios` para chamar a API, sempre por um cliente central em `frontend/lib/api.ts`, e `@supabase/supabase-js` para o login do operador (só a chave pública no navegador).
**Motivo:** escolha do Gabriel. Tailwind é rápido para o time montar telas responsivas; as cores da identidade viram classes pelo `@theme` (ver [frontend/identidade-visual.md](frontend/identidade-visual.md)). Os ícones de evento e a marca continuam os desenhados em `frontend/identidade/`.
**Aprovado por:** Gabriel, 28/11/2026.

## D-001 · Stack e hospedagem · 28/11/2026

**Decisão:**

| Peça | Escolha | Onde roda |
| --- | --- | --- |
| Frontend | Next.js (TypeScript) | Vercel |
| Backend | Python 3.12 + FastAPI | Railway |
| Banco | Postgres gerenciado | Supabase |
| Detector de eventos | Regras em Python (sem IA) | Backend |
| Triagem | Claude (Anthropic), modelo diferente do detector | Backend |

**Motivo:** o problema é quase todo dado e ML, e os scripts oficiais e o avaliador são Python. Next.js o Gabriel já conhece. Vercel, Railway e Supabase sobem em minutos e o Claude opera tudo por CLI, o que cabe no prazo de hoje.
**Descartado:** NestJS (exigiria Python à parte para o ML, três peças em vez de duas); AWS hoje (mais tempo de configuração e mais pontos para errar a segurança; migrar depois é levar um container e um Postgres); Render grátis (dorme e demora ~50 s para acordar).
**Risco conhecido:** memória do backend no replay da rede inteira. Mitigação: pré-processar os dados por linha.
**Aprovado por:** Gabriel, 28/11/2026.

## D-000 · Divisão frontend/backend · 28/11/2026

**Decisão:** o projeto tem `frontend/` e `backend/` separados. O frontend só fala com o backend pela API.
**Motivo:** pedido do Gabriel; mantém chaves e dados longe do navegador.
**Aprovado por:** Gabriel.
