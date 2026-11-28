# Quadro: quem está fazendo o quê

Uma pessoa por área. Antes de criar uma branch, olhe aqui e no GitHub (ver "Antes de criar a branch" em [gitflow.md](gitflow.md)). Ao criar a branch, atualize a sua linha no mesmo PR. Ao terminar a área, marque como feita.

| Área | Pessoa | Branch | PR | Situação |
| --- | --- | --- | --- | --- |
| Backend previsão + tela do passageiro (Nível 1) | gaabrielpereiraa | `feat/previsao-nivel1` | #11 | feita; coordenadas para o mapa em `feat/previsao-coordenadas` (juuj-carneiro, campos novos opcionais) |
| Frontend: componentes, operador, visual da tela do passageiro (mapa da rota pendente) | juuj-carneiro | `feat/frontend-operador-fila` | | #13, #14, #16, #21, #24 e #27 feitos; fila do operador ligada ao back (/eventos e /triagem); falta mostrar /avisos no passageiro |
| Detector de eventos (Nível 2) | antoniolenzcesar | `feat/detector-eventos` | | buraco e comboio por regras, validados nos 5 exemplos; falta rota e ligar à triagem |
| Triagem (Nível 3) | antoniolenzcesar | `feat/triagem-agente` | | triagem + revisor (outro modelo) rodando no replay (#20); falta Supabase e aviso ao passageiro |
| Modo ao vivo (GPS da SMTR) na previsão e na tela | gaabrielpereiraa | `feat/previsao-ao-vivo` | #23 | feita (D-005); detector e triagem seguem no replay |
| Mapa com fundo CARTO (chave na Vercel) | gaabrielpereiraa | `fix/mapa-carto` | | em andamento |
| Deploy | gaabrielpereiraa | `chore/modelo-versionado` | | Railway e Vercel publicam sozinhos da `main`; modelo versionado (D-004) |
