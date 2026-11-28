# Interface responsiva (mobile primeiro)

O passageiro está no ponto, com o celular na mão. Por isso a tela nasce para o celular e cresce para o desktop, nunca o contrário.

## Regras

- **Classe sem prefixo é o celular.** O Tailwind já é mobile primeiro: `md:` e `lg:` só acrescentam ajustes para telas maiores.

  ```tsx
  {/* celular: uma coluna; a partir de md (768 px): duas */}
  <ul className="grid gap-4 md:grid-cols-2">
  ```

- Use só os pontos de quebra padrão do Tailwind (`sm` 640, `md` 768, `lg` 1024). Não crie outros. Conteúdo com largura máxima de 1040 px (`max-w-[1040px] mx-auto px-4`).
- **Funciona a partir de 320 px de largura** sem rolagem para o lado.
- Medidas flexíveis: `w-full`, `grid`, `flex`, `max-w-*`. Evite largura fixa (`w-[400px]`) em blocos.
- **Alvo de toque com pelo menos 40 px de altura** (`min-h-10`, o tamanho dos botões do guia visual).
- Texto base de 16 px e nada de `user-scalable=no`: a pessoa precisa poder dar zoom até 200%.
- A tela do operador também abre no celular, mesmo que o uso principal seja no computador.

## Como testar

No Chrome, abra o DevTools (F12) e ligue o modo dispositivo (Ctrl+Shift+M). Confira em 320 px, 375 px, 768 px e 1280 px. Dê zoom de 200% e veja se nada quebra.
