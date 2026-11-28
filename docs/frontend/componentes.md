# Componentes

Cada pedaço da tela que tem nome próprio vira um componente: o cartão de previsão, a etiqueta de status, o botão "Ouvir", o cartão de alerta. Página só monta componentes, não desenha tudo sozinha.

## Onde fica cada coisa

```
frontend/
├── app/                      páginas (rotas do Next.js)
│   ├── page.tsx              tela do passageiro
│   └── operador/page.tsx     tela do operador
├── components/               componentes usados por mais de uma tela
│   ├── EtiquetaStatus.tsx
│   └── BotaoOuvir.tsx
├── lib/
│   ├── api.ts                cliente axios, único lugar que fala com o backend
│   └── supabase.ts           login do operador (só a chave pública)
└── identidade/               cores, fontes, logo, ícones
```

- Componente usado **só por uma tela** fica junto dela (ex.: `app/operador/CartaoAlerta.tsx`). Quando a segunda tela precisar, ele vai para `components/`.
- Estilo com **classes do Tailwind** no próprio componente, usando só as cores da identidade ([identidade-visual.md](identidade-visual.md)). Não instale outra biblioteca de estilo ou de componentes sem falar com o Gabriel.
- Classe que se repete em vários lugares vira **componente**, não `@apply`. Ex.: em vez de copiar as classes do botão principal, crie `components/Botao.tsx`.
- Pasta nova dentro de `frontend/` passa pelo Gabriel ([estrutura-de-pastas.md](../estrutura-de-pastas.md)).

## Nomes

- Arquivo e componente com o **mesmo nome, em PascalCase e em português**: `CartaoPrevisao.tsx` exporta `CartaoPrevisao`.
- O nome diz **o que é**, não onde aparece: `EtiquetaStatus`, não `BolinhaVerdeDaHome`.
- Props com nomes claros e tipadas:

  ```tsx
  type Props = { linha: string; minutos: number; status: "no-horario" | "atraso" };

  export function CartaoPrevisao({ linha, minutos, status }: Props) { ... }
  ```

- `linha`, `stop_id` e `id_veiculo` são sempre `string`, nunca `number` (a linha `006` vira `6`).

## Reuso

- **Antes de criar, procure** em `components/`, na pasta da tela e no `guia-visual.html`. Busque pelo que o componente mostra (`grep -rni "etiqueta" frontend/app frontend/components`). Se já existe algo parecido, use ou generalize com uma prop nova. Passo a passo em [boas-praticas.md](../boas-praticas.md#reusar-antes-de-criar).
- Não copie e cole um componente para mudar uma cor. Crie uma prop (ex.: `variante: "principal" | "secundario"`).
- Componente não chama a API direto. A página busca os dados (pelas funções de `lib/api.ts`) e passa por props. Assim o mesmo cartão serve com dado real e em teste.
- Não crie componente "para o futuro". Só quando uma tela precisa.
