# Acessibilidade básica (já no obrigatório)

Pelo [escopo](../escopo.md), o básico entra junto com a tela do passageiro, desde o primeiro PR: HTML semântico, botão "Ouvir" e contraste. A regra completa está em [acessibilidade.md](../acessibilidade.md); aqui fica o que fazer no código.

## HTML semântico

- `<button>` para ação, `<a>` para navegação. Nunca `<div onClick>`.
- Todo campo tem `<label htmlFor>`. Placeholder não é label.
- Um `<h1>` por página, títulos em ordem. Use `<header>`, `<main>`, `<nav>`, `<footer>`.
- Ícone decorativo com `aria-hidden="true"`; imagem que informa tem `alt`.
- A previsão que se atualiza sozinha fica dentro de `aria-live="polite"`.

## Botão "Ouvir"

- Toda previsão tem um botão **Ouvir**, que lê em voz alta: *"Linha 629, sentido Saens Peña. Próximo ônibus em 4 minutos."*
- Use `window.speechSynthesis` com `lang = "pt-BR"` (já vem no navegador, sem biblioteca). Tenha também um botão para parar.
- Fala "4 minutos", não "00:04:00". Hora do Rio, nunca UTC.
- Fica num componente só (`components/BotaoOuvir.tsx`), reusado em todo lugar.

## Contraste e cor

- Texto com contraste de pelo menos **4,5:1**. Use os pares de cor da tabela de acessibilidade do `guia-visual.html`, que já foram conferidos.
- Cor nunca é a única pista: status tem ícone e texto.
- Fonte base de 16 px.

## Teclado

- Tudo funciona com Tab, Enter, Espaço e Esc.
- Foco sempre visível. Não use `outline-none` sem pôr outro no lugar (o guia usa `focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-azul-noite`).
