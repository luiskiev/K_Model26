# K_Model26
Sistema de análise e apoio à decisão para apostas desportivas.

## Se estás a ter erro "Failed to fetch" (CORS)
Usa o **proxy local** incluído neste projeto.

## Passo-a-passo (sem complicar)
1. Abre a pasta do projeto.
2. Inicia o proxy:
   - **Windows:** duplo clique em `run_proxy.bat`
   - **Mac/Linux:** correr `./run_proxy.sh` no terminal
3. Abre `dashboard.html` no browser.
4. Cola o teu Token BSD.
5. Deixa `Proxy URL = http://localhost:8787`.
6. Clica **Atualizar jogos BSD**.
7. Ao escolher um jogo, o dashboard tenta carregar o detalhe desse jogo (`/events/{id}`) para atualizar odds/equipas.

Se estiver tudo certo, deixas de ver o erro de CORS.

## Modo A — dados reais BSD
- O dashboard chama o proxy local (`/api/events`), e o proxy chama a BSD com o teu token.

## Modo B — demo/manual
- Se a API estiver indisponível, usa **Modo Demo** para continuar a análise.

## Ficheiros
- `dashboard.html`: dashboard com integração BSD (direta ou via proxy).
- `bsd_proxy.py`: proxy local para evitar bloqueio CORS.
- `run_proxy.sh` e `run_proxy.bat`: arranque rápido do proxy.
- `API_ANALISE_E_ARQUITETURA.md`: blueprint técnico completo.
