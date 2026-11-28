# Checklist de PR do frontend

Copie para a descrição do PR e marque. Se algum item não vale para o seu PR, escreva por quê.

## Regras do evento

- [ ] Nenhum dado fixo no código fingindo ser ao vivo. Tudo o que aparece vem da API.
- [ ] Se a tela mostra replay, o horário simulado está visível.

## Identidade visual

- [ ] Só as classes de cor da identidade (`bg-azul-rio`, `text-atencao`...). Nenhuma cor padrão do Tailwind (`blue-500`) nem hex solto.
- [ ] Ícone de evento vem de `frontend/identidade/icones/`. Ícone de interface vem do `lucide-react`, com `strokeWidth={1.5}`.
- [ ] Logo sem distorção, versão certa para o fundo.

## Responsivo

- [ ] Classes sem prefixo para o celular, `md:`/`lg:` só para telas maiores.
- [ ] Testado em 320 px, 375 px, 768 px e 1280 px, sem rolagem para o lado.
- [ ] Zoom de 200% sem quebrar. Botões com pelo menos 40 px de altura.

## Componentes

- [ ] Procurei em `components/` e na tela atual antes de criar um componente. Reaproveitei ou generalizei com prop em vez de copiar.
- [ ] Procurei em `lib/api.ts` e `backend/app/routes/` antes de pedir ou criar endpoint. Usei ou adaptei de leve o que existia.
- [ ] A descrição do PR diz o que foi reaproveitado (ou por que nada servia).
- [ ] Nome em PascalCase e em português, props tipadas, estilo com Tailwind (sem `@apply` para repetir classe).
- [ ] Componente não chama a API direto.
- [ ] `linha`, `stop_id` e `id_veiculo` como `string`.

## API e segurança

- [ ] Toda chamada passa por uma função de `lib/api.ts` (nenhum `fetch` ou axios solto).
- [ ] Cada endpoint consumido tem o guard certo no backend (conferi em `backend/app/routes/`).
- [ ] 401, 403, erro, carregando e vazio tratados na tela, com mensagem em português.
- [ ] Nenhum segredo no código nem em `NEXT_PUBLIC_*`. Nenhum dado pessoal novo coletado.
- [ ] Horário mostrado na hora do Rio.

## Acessibilidade

- [ ] HTML semântico (`button`, `label`, títulos em ordem, `main`).
- [ ] Botão "Ouvir" em toda previsão, lendo em pt-BR.
- [ ] Contraste ≥ 4,5:1 e status com ícone e texto.
- [ ] Usei a tela só com o teclado. Lighthouse (Acessibilidade) sem erro novo.

## Git

- [ ] Branch `feat/`, `fix/` ou `docs/` a partir da `main` atualizada, rebase antes do PR.
- [ ] `npm run build` passa sem erro.
- [ ] `git diff --staged` sem `.env`, chave ou arquivo de `data/`.
