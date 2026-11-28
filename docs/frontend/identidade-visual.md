# Identidade visual

A marca do protótipo é **No Ponto**. Tudo está em [`frontend/identidade/`](../../frontend/identidade/README.md). Abra o `guia-visual.html` no navegador: ele mostra cores, fontes, ícones e os componentes já desenhados (cartão de previsão, etiqueta de status, cartão de alerta do operador).

**Regra:** não invente cor, fonte, raio ou ícone. Se faltar algo, peça a quem cuida da identidade antes de criar.

## Como usar no código

- **Estilo com Tailwind CSS.** As cores, fontes e raios do `tokens.css` viram classes do Tailwind num lugar só, o `app/globals.css`:

  ```css
  /* app/globals.css */
  @import "tailwindcss";
  @import "../identidade/tokens.css";

  /* Liga os tokens da identidade às classes do Tailwind. Não repita hex aqui. */
  @theme inline {
    --color-azul-rio: var(--azul-rio);
    --color-azul-ceu: var(--azul-ceu);
    --color-azul-noite: var(--azul-noite);
    --color-vermelho-carioca: var(--vermelho-carioca);
    --color-amarelo-sol: var(--amarelo-sol);
    --color-nevoa: var(--nevoa);
    --color-linha: var(--linha);
    --color-cinza-texto: var(--cinza-texto);
    --color-azul-claro: var(--azul-claro);
    --color-no-horario: var(--no-horario);
    --color-no-horario-fundo: var(--no-horario-fundo);
    --color-atencao: var(--atencao);
    --color-atencao-fundo: var(--atencao-fundo);
    --color-critico: var(--critico);
    --color-critico-fundo: var(--critico-fundo);
    --font-sans: var(--fonte);
    --font-mono: var(--fonte-dados);
    --radius-p: var(--raio-p);
    --radius-cartao: var(--raio);
  }
  ```

  Depois é só usar: `bg-azul-rio text-white rounded-p`, `text-cinza-texto`, `bg-atencao-fundo text-atencao`, `font-mono`.
- **Só as cores da identidade.** Nada de `bg-blue-500`, `text-red-600` ou valor solto como `bg-[#0A75C9]`. Se a cor mudar, muda só no `tokens.css`.
- **Fontes:** Public Sans nos textos (`font-sans`, o padrão), IBM Plex Mono em linha, veículo e horário (`font-mono`). Carregue com `next/font/google`, que já vem no Next.js.
- **Logo:** use os SVGs de `logo/` sem girar, esticar, sombrear ou trocar a cor. Sobre fundo azul ou escuro, a versão `negativo`. Abaixo de 32 px, `favicon.svg`.
- **Ícones de evento e de marca:** os de `icones/` (atraso, viagem não saiu, mudança de itinerário, comboio, buraco de intervalo, ponto, veículo, ao vivo). São desenho próprio, não troque por um da biblioteca.
- **Ícones de interface** (menu, fechar, voltar, busca, alto-falante do "Ouvir", sair): use o [Lucide](https://lucide.dev), pacote `lucide-react`. Para combinar com os ícones da identidade (traço 1,5 em grade de 24):

  ```tsx
  import { Volume2 } from "lucide-react";

  <Volume2 size={16} strokeWidth={1.5} className="text-cinza-texto" aria-hidden="true" />
  ```

  Ícone sozinho num botão precisa de nome acessível (`aria-label="Ouvir previsão"`).
- **Faixa do calçadão** (`elementos/calcadao.svg`): só no cabeçalho.

## Cor com significado

- O **vermelho-carioca é da marca, não é erro.** Ele marca o sol do logo e a posição ao vivo.
- Status usa a escala própria: `--no-horario`, `--atencao`, `--critico`, cada uma com o seu `-fundo`.
- Status sempre leva **ícone e texto** junto da cor. Cor sozinha não basta (ver [acessibilidade.md](acessibilidade.md)).
- `--azul-ceu` nunca leva texto branco por cima (contraste baixo).

## Tom dos textos

Frases curtas, sem jargão, como se falasse com quem está no ponto: "Próximo ônibus em 4 min", não "ETA: 00:04:00". Horário na hora do Rio.
