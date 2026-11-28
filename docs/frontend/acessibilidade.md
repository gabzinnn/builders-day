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

## Botão de acessibilidade (leitor da página)

Um ícone fixo no canto da tela (`components/Acessibilidade.tsx`, montado em `app/layout.tsx`), como nos sites acessíveis. Ao abrir:

- **Ouvir a página** lê o conteúdo principal em voz alta, na ordem da tela, com **Pausar** e **Parar** (a tecla Esc também para). O trecho lido fica marcado na tela e a tela rola até ele. Cada elemento é falado como um leitor de tela faria ("Botão: Atualizar", "Campo Linha: 371", "Link: Passageiro", "Título: …"). Textos longos são divididos em frases de até ~220 caracteres, porque o Chrome corta falas muito longas.
- **Ouvir o que eu tocar** fala o botão, o link ou o texto que a pessoa toca ou foca, e a ação acontece normalmente.
- **Velocidade da voz** (devagar, normal, rápido), **tamanho do texto** (100 a 150%) e **alto contraste** (modo escuro de contraste forte).
- As escolhas ficam só no aparelho (`localStorage`), sem enviar nada a servidor.

Regras para quem mexe nas telas:

- O leitor lê o que o HTML já diz. Por isso valem as regras acima: títulos em ordem, `label` nos campos, `aria-label` em ícone sozinho. Ícone decorativo com `aria-hidden="true"` não é lido; ícone com informação leva `aria-label` (ex.: a seta "depois" entre duas linhas).
- O que não deve ser lido (o próprio painel, os controles do mapa) usa `data-nao-ler` ou `aria-hidden`.
- O alto contraste inverte só o bloco `#app-raiz` do layout; o botão fica fora dele. Não ponha elementos `position: fixed` dentro do `#app-raiz`.
- Vale a voz do navegador (`speechSynthesis`, `pt-BR`). Quem usa NVDA, VoiceOver ou TalkBack já tem o próprio leitor, e o botão não atrapalha.
