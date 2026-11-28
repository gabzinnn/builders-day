# Acessibilidade (pessoas cegas e com baixa visão)

Quem espera ônibus no ponto inclui pessoas cegas e com baixa visão. A tela do passageiro precisa funcionar **sem enxergar a tela**, com leitor de tela (NVDA, VoiceOver, TalkBack) e com leitura em voz própria.

## Leitura em voz

- Toda previsão tem um botão **"Ouvir"** que lê a resposta em voz alta, por exemplo: *"Linha 629, sentido Saens Peña. Próximo ônibus em 4 minutos, depois em 11 minutos."*
- Use a API do navegador `window.speechSynthesis` com `lang = "pt-BR"`. Já vem no navegador, não precisa de biblioteca.
- A voz fala números como o passageiro entende: "4 minutos", não "00:04:00". Horário em hora do Rio, não UTC.
- O botão tem também atalho de teclado, e há um botão para parar a leitura.
- Alerta ao passageiro (texto aprovado pelo operador) também pode ser ouvido.

## Leitor de tela

- **HTML semântico primeiro:** `<button>` para botão, `<label>` ligado a cada campo, `<h1>`… em ordem, `<main>`, `<nav>`.
- Toda imagem que informa algo tem `alt`. Ícone decorativo tem `alt=""` ou `aria-hidden="true"`.
- **Atualização ao vivo** da previsão fica numa região `aria-live="polite"`, para o leitor anunciar a mudança sem o usuário procurar.
- Mapa nunca é a única forma de informação. Tudo o que o mapa mostra também aparece em texto.

## Teclado

- Tudo funciona só com teclado (Tab, Enter, Espaço, Esc).
- O foco é sempre visível (não remova o `outline` sem pôr outro no lugar).
- Ordem do Tab segue a ordem da leitura.

## Visão

- Contraste mínimo 4,5:1 para texto (WCAG AA). Confira com a ferramenta do navegador.
- Texto aumenta até 200% sem quebrar a tela.
- Cor nunca é a única pista: "atrasado" tem texto ou ícone, não só vermelho.
- Fonte base de pelo menos 16px.

## Como testar antes de entregar

1. Use a tela inteira só com o teclado.
2. Ligue o leitor de tela do sistema e faça uma consulta de previsão de olhos fechados.
3. Rode o Lighthouse (aba Acessibilidade) no Chrome e corrija o que aparecer.
