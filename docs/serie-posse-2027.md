# Série "Quem toma posse em 2027"

Série especial de janeiro de 2027 (recesso do Congresso) que apresenta, estado por estado, os deputados federais e senadores eleitos que tomam posse em 1º de fevereiro de 2027.

## Decisões do João

- **Período:** 1 a 31 de janeiro de 2027. A rotina diária de notícias e as outras séries ficam pausadas em janeiro e voltam em 1º/02.
- **Ordem:** por estado (27 estados em 27 dias; os dias livres ficam para abertura, encerramento e extras).
- **Por dia:** dois carrosséis (um de deputados, um de senadores), um vídeo longo no YouTube e Shorts chamando para o vídeo.
- **Nomes e fotos:** exceção à regra de não identificar parlamentares, só nesta série: nome, partido e foto oficial (Câmara, Senado ou TSE), com o mesmo formato e só dados públicos para todos.
- **Vídeo longo:** narrado pela **voz da Lupa** (pt-BR-FranciscaNeural, -5%), com a Lupa na tela, decisão de 12/12/2026 depois do teste com a voz do João. Formato do teste: `posts/serie-posse-2027/teste-ac/lupa/video.json` (capa em tela cheia, uma tela `yt_XX.png` por parlamentar com o visual `imagem`, redes e fim; `cta_pos: abertura`).
- **Capa e miniatura:** `scripts/capa_posse.py` (foto do Congresso ao fundo, título "Quem toma posse em 2027", nome do estado e fotos de todos).

## Teste pronto

`posts/serie-posse-2027/teste-ac/`: carrosséis (`deputados_*.png`, `senadores_*.png`), telas do vídeo (`yt_*.png`), capa (`capa_video.png`), miniatura (`thumb.jpg`), Short de teste e o vídeo com a Lupa (`lupa/video.mp4`).

## Pendente

- Conferir todos os dados com as fontes oficiais (TSE, Câmara, Senado) antes de publicar.
- Coletar e conferir os outros 26 estados.
- Calendário de 1 a 31/01, rascunhos/agendamentos no Metricool e pausa das rotinas em janeiro.
