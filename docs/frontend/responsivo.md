# Interface responsiva (mobile primeiro)

O passageiro está no ponto, com o celular na mão. Por isso a tela nasce para o celular e cresce para o desktop, nunca o contrário.

## Regras

- **Escreva o CSS para o celular primeiro.** O estilo padrão é o da tela pequena. Telas maiores ganham ajustes com `@media (min-width: ...)`.

  ```css
  .lista { display: grid; gap: 16px; }                 /* celular: uma coluna */
  @media (min-width: 720px) {
    .lista { grid-template-columns: 1fr 1fr; }          /* tablet e desktop */
  }
  ```

- Use os mesmos pontos de quebra em todo o projeto: **720 px** (o do guia visual) e, se precisar, **1040 px** (largura máxima do conteúdo).
- **Funciona a partir de 320 px de largura** sem rolagem para o lado.
- Medidas flexíveis: `%`, `fr`, `minmax`, `max-width`. Evite largura fixa em px para blocos.
- **Alvo de toque com pelo menos 40 px de altura** (é o tamanho dos botões do guia visual).
- Texto base de 16 px e nada de `user-scalable=no`: a pessoa precisa poder dar zoom até 200%.
- A tela do operador também abre no celular, mesmo que o uso principal seja no computador.

## Como testar

No Chrome, abra o DevTools (F12) e ligue o modo dispositivo (Ctrl+Shift+M). Confira em 320 px, 375 px, 768 px e 1280 px. Dê zoom de 200% e veja se nada quebra.
