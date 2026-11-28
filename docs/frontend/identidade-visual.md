# Identidade visual

A marca do protótipo é **No Ponto**. Tudo está em [`frontend/identidade/`](../../frontend/identidade/README.md). Abra o `guia-visual.html` no navegador: ele mostra cores, fontes, ícones e os componentes já desenhados (cartão de previsão, etiqueta de status, cartão de alerta do operador).

**Regra:** não invente cor, fonte, raio ou ícone. Se faltar algo, peça a quem cuida da identidade antes de criar.

## Como usar no código

- **Cores, raios e espaço:** importe `tokens.css` uma vez em `app/layout.tsx` e use as variáveis.

  ```tsx
  // app/layout.tsx
  import "../identidade/tokens.css";
  ```

  ```css
  .botaoPrincipal { background: var(--azul-rio); border-radius: var(--raio-p); }
  ```

  Nunca escreva o hex direto (`#0A75C9`). Se a cor mudar, muda num lugar só.
- **Fontes:** Public Sans nos textos, IBM Plex Mono em linha, veículo e horário (`var(--fonte)` e `var(--fonte-dados)`). Carregue com `next/font/google`, que já vem no Next.js.
- **Logo:** use os SVGs de `logo/` sem girar, esticar, sombrear ou trocar a cor. Sobre fundo azul ou escuro, a versão `negativo`. Abaixo de 32 px, `favicon.svg`.
- **Ícones:** os de `icones/`, um por tipo de evento, em 16 px na cor do texto secundário.
- **Faixa do calçadão** (`elementos/calcadao.svg`): só no cabeçalho.

## Cor com significado

- O **vermelho-carioca é da marca, não é erro.** Ele marca o sol do logo e a posição ao vivo.
- Status usa a escala própria: `--no-horario`, `--atencao`, `--critico`, cada uma com o seu `-fundo`.
- Status sempre leva **ícone e texto** junto da cor. Cor sozinha não basta (ver [acessibilidade.md](acessibilidade.md)).
- `--azul-ceu` nunca leva texto branco por cima (contraste baixo).

## Tom dos textos

Frases curtas, sem jargão, como se falasse com quem está no ponto: "Próximo ônibus em 4 min", não "ETA: 00:04:00". Horário na hora do Rio.
