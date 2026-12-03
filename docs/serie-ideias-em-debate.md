# Série "Ideias em Debate"

Série de posts (carrossel + Reel/Short) que apresenta propostas em discussão no país, uma por episódio, de forma apartidária. A 1ª temporada parte do **Livro Amarelo** (resumo do plano de governo do partido Missão, 2026), mas cada episódio trata do **tema**, não do partido.

- **Frequência:** dia sim, dia não (decisão do João, 03/12/2026). Os dias e episódios estão em `config/serie_ideias.json`.
- **Selo:** `IDEIAS EM DEBATE · EP. N` (capa do carrossel, rodapé de cada slide e campo `"selo"` do short.json).
- **Pasta de cada episódio:** `posts/serie-ideias/epNN-<tema>/` com `carrossel.json`, `short.json`, as artes geradas e `fontes.md`.
- **Modelo pronto:** `posts/serie-ideias/ep01-fila-sus/` (carrossel de 7 slides com fotos + Short no Padrão 2).

## Regras de imparcialidade (obrigatórias)

1. Sempre atribuir: "o Livro Amarelo propõe…", "segundo o plano do partido Missão…". Nunca escrever a proposta como fato ou como algo bom/ruim.
2. Nada de slogans do livro como título ("Prendeu, matou?", "Remédio amargo", "Estado Novo"). Títulos neutros, em forma de pergunta.
3. Sem foto ou nome de políticos. O partido aparece só como autor do documento. O prefácio (que ataca outros partidos e líderes) nunca é citado.
4. Números do livro só com a fonte citada e, sempre que possível, conferidos com o dado oficial.
5. Todo episódio mostra **como é hoje** (lei e dados oficiais), **o que tramita no Congresso** sobre o tema (de qualquer partido) e **o que está em jogo** (se mudar / se nada mudar).
6. Slide "O debate" com pelo menos uma visão a favor e uma crítica de especialistas ou entidades (nunca parlamentares, ministros, governantes, partidos ou candidatos), lidas na íntegra; se faltar um lado, usar "Ponto de atenção" e avisar no relatório.
7. Aviso fixo no slide da proposta: "O Legiscópio não apoia partidos."
8. Temas muito polarizados (cotas, segurança) exigem juristas/pesquisadores dos dois lados e linguagem ainda mais cuidadosa.

## Formato

**Carrossel (7 slides, 1080x1350, `scripts/carrossel.py` v2):**
1. `capa` com foto de fundo (pergunta como título, rótulo "Proposta em debate", subtítulo com a fonte da proposta)
2. `numero` com o dado que mostra o tamanho do problema (foto escurecida ao fundo)
3. `texto` "O que o livro propõe" (com foto na faixa de cima + nota com a fonte e o aviso)
4. `texto` "Como é hoje" (lei atual, dados oficiais e projetos no Congresso; foto na faixa)
5. `jogo` "O que está em jogo"
6. `visoes` "O debate"
7. `final` com pergunta de uma palavra ("Comenta X ou Y") e "Acompanhe os projetos sobre … no app"

**Reel/Short (Padrão 2, 60 a 90 s):** mesmo roteiro do carrossel em 7 cenas, gancho de situação do dia a dia ou ideia comum corrigida, cena "O que está em jogo" e fechamento "Comenta X ou Y". Gerado por `short_video.gerar()` a partir de `posts/serie-ideias/epNN-<tema>/short.json`.

**Fotos:** só de bancos livres via `scripts/imagens.py` (Wikimedia Commons, que inclui fotos da Agência Brasil e Agência Brasília): use `{"commons": "File:…"}` com o título exato de um arquivo que você encontrou e conferiu (licença CC BY, CC BY-SA, CC0 ou domínio público), ou `{"busca": "termos"}` com termos que descrevam a cena (lugar, objeto, serviço). Nunca imagem que mostre um político identificável. O crédito sai impresso no slide.

## Episódios da 1ª temporada (notas do Livro Amarelo)

| Ep | Pasta | Tema (pergunta) | O que o livro propõe (resumo do Legiscópio) |
|---|---|---|---|
| 1 | ep01-fila-sus | Fila do SUS por gravidade, e não por ordem de chegada? | Cap. VII "SUS Fila Zero": trocar a fila cronológica por prioridade de risco; sistema digital com telemedicina e IA (inspirado no DoctorSV, de El Salvador); prontuário eletrônico nacional (PRONTO); modelo hub-and-spoke; fundo de modernização do acesso com repasses condicionados. |
| 2 | ep02-municipios | Sua cidade deveria se fundir com a vizinha? | Cap. III "Grande Consolidação Municipal": fundir municípios fiscalmente inviáveis, de 5.570 para cerca de 1.656 (tese de amálgamas da UFPB); critérios de viabilidade fiscal (receita própria de IPTU, ISS e ITBI de pelo menos 10% da receita total, como na PEC 188/2019), geográfica, econômica e urbana; antigas sedes viram distritos/subprefeituras; transição no FPM. Dado citado: quase 90% dos municípios gastam mais com pessoal do que arrecadam em tributos próprios; R$ 5,2 bi em shows em 2024-2025 (conferir). |
| 3 | ep03-terras-raras | Terras raras: o Brasil pode virar potência com elas? | Cap. XI: Brasil com a 2ª maior reserva; planta-piloto de separação e refino em 2029-2030; acordos com EUA, UE e Japão; zonas econômicas especiais para processamento; consórcio liderado pelo BNDES; PEC declarando terras raras questão de segurança nacional; licenciamento pela Lei 15.190/2025. |
| 4 | ep04-prefeito-metas | Prefeito que não cumpre meta deveria ficar inelegível? | Cap. IV "Lei de Responsabilidade Gerencial": metas (IDEB, vacinação, saneamento, crescimento, integridade, eficiência fiscal); Comissariado Federal de Gestão Pública com comissários nos municípios; tutela gerencial com dupla assinatura; inelegibilidade superveniente e cassação por "improbidade gerencial"; cláusula antimáfia (STJ dissolve administrações capturadas pelo crime); fundo partidário e eleitoral ligado ao desempenho dos prefeitos. |
| 5 | ep05-salario-minimo | Aposentadoria e BPC deveriam deixar de seguir o salário mínimo? | Cap. I: PEC de transição baseada na "PEC do Equilíbrio Fiscal" (2024): benefícios previdenciários e assistenciais corrigidos só pela inflação, desvinculação dos pisos de saúde e educação, revisão do abono salarial, redução de renúncias fiscais; economia projetada de R$ 1,1 trilhão até 2031 (segundo o livro); fim de supersalários, mudanças nas emendas. Procurar a PEC na Câmara e a tramitação. |
| 6 | ep06-bolsa-familia | Bolsa Família ou frente de trabalho? | Cap. V "Frentes Cidadãs": substituir o Bolsa Família por frentes de trabalho remuneradas para quem está em idade ativa, em projetos de interesse público, para incentivar a entrada no mercado formal. |
| 7 | ep07-cotas | Cotas ou bolsas por mérito na universidade? | Cap. IX: priorizar a educação básica; abolir o sistema de cotas e criar bolsas por mérito; ampliar vagas de STEM; ordem disciplinar rígida e ranking de disciplina ligado ao VAAR; universalizar o modelo do Ceará. Tema muito polarizado: dados oficiais sobre o efeito das cotas (Lei 12.711/2012 e revisão de 2023) e especialistas dos dois lados. |
| 8 | ep08-faccoes | Facções: até onde o Estado pode ir? | Cap. II: "Direito Penal do Inimigo" (Günther Jakobs) contra facções; estado de defesa em áreas dominadas; Lei Antifacção (banimento judicial de facções, retirada de direitos políticos e civis de membros, inversão do ônus da prova no confisco de bens, tribunais especializados); federalização; GLO; superpresídios no modelo do CECOT. Episódio mais sensível: juristas sobre a Constituição (direitos fundamentais, cláusulas pétreas) e projetos de lei antifacção que tramitam. Nunca usar o slogan do capítulo. |

Possíveis episódios de uma 2ª temporada: desfavelização (cap. XIV), Zonas Econômicas Especiais no Nordeste (cap. X), infraestrutura e ferrovias (cap. VI), Lei Rouanet e fusão MEC-MinC (cap. VIII), política externa (cap. XIII).
