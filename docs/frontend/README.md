# Guia do frontend

Para quem vai fazer a parte visual (Next.js, TypeScript). Leia na ordem antes do primeiro PR. As regras gerais continuam valendo: [CLAUDE.md](../../CLAUDE.md), [gitflow](../gitflow.md), [boas práticas](../boas-praticas.md).

| # | Arquivo | O que exige |
| --- | --- | --- |
| 1 | [identidade-visual.md](identidade-visual.md) | Usar só as cores, fontes, logo e ícones de `frontend/identidade/` |
| 2 | [responsivo.md](responsivo.md) | Mobile primeiro, funciona de 320 px a desktop |
| 3 | [componentes.md](componentes.md) | Onde fica cada componente, como nomear e quando reusar |
| 4 | [api.md](api.md) | Toda chamada ao backend passa pelo cliente axios de `lib/api.ts` |
| 5 | [seguranca.md](seguranca.md) | Guards no backend, 401/403, nada de segredo no navegador, LGPD |
| 6 | [acessibilidade.md](acessibilidade.md) | HTML semântico, botão "Ouvir", contraste, teclado |
| 7 | [checklist-pr.md](checklist-pr.md) | O que conferir antes de abrir o PR |

## As telas

- **Passageiro** (`app/page.tsx`): escolhe linha e ponto, vê quando o próximo ônibus chega, ouve a resposta. Anônimo, sem login.
- **Operador** (`app/operador/`): vê os alertas, a sugestão da triagem, e aceita, rejeita ou ajusta. Com login.

## Duas regras do evento que passam pela tela

- **Horário simulado sempre visível.** Se a tela mostra um replay, o horário simulado aparece no topo (ver o exemplo no guia visual). Esconder isso desclassifica.
- **Nada de resultado fixo no código.** Toda previsão e todo alerta na tela vem da API. Dado de exemplo só em teste, nunca no deploy.
