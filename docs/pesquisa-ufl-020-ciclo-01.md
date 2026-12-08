# Quadra 90 — pesquisa UFL 16.6.1 / ciclo 01
Data: 2026-12-07. Status: pesquisa e prototipagem independente; não integrado à partida 0.1.7.
## Escopo e propriedade intelectual
11 contra 11 com controle direto. Atletas, clubes, escudos, estádios, uniformes, rostos, tatuagens e identidade visual fictícios. Nenhum recurso, código, curva, modelo, textura, animação, áudio ou parâmetro proprietário dos jogos de referência será reutilizado. Manter manifesto de procedência/licença de cada asset próprio ou licenciado; sem semelhanças deliberadas com pessoas reais. Não alterar os gatilhos de compilação Android nesta fase.
## Evidência direta
Reabertos os cinco volumes e extraído o XAPK; cinco APKs com 32.900 entradas (base 1.127; recursos 1: 1.925; recursos 2: 20.450; recursos 3: 9.380; ARM64: 18). Totais conferem com inventário anterior. Os ZIPs externos foram lidos/extraídos; não se executou o jogo. Arquivos .gcfg e .tsc amostrados possuem cabeçalho ARCH binário, não decodificado. Nomes indicam subsistemas e não provam algoritmos ou comportamento.
- assets_install_time_1: assets/ufl_shared/fx/grass3d.fx, grass_damage.fx; assets/materials/programs/include/skinning.h, cloth_lighting_helper.h, shadow_fetch_pcf.h; materiais da torcida e cabelo. Conceito: materiais especializados e custo dependente da câmera.
- assets_install_time_2: assets/configs/camera/ (22 entradas); gameplay/aspect_ratio_multiplyer_z.f2curv, replay_camera_config.gcfg. Separar câmeras e proporções; parâmetros do UFL não conhecidos.
- assets/configs/motion_params_solver/ (392 entradas): curvas nomeadas de tempo, distância e direção de contato com a bola; bases .mmdb (126 no pacote 2 e 61 no pacote 3). Não comprova motion matching. Conceito: selecionar movimento por contexto e contato.
- assets/configs/assist/heatmap/attack/free_path_buff_layer_component.gcfg, free_zone_buff_layer_component.gcfg; utility_ai/assist_pass_interception.gcfg, team_pressing.gcfg. Conceito: avaliar espaço, tempo de chegada, cobertura, risco.
- assets/test_scenario/development/abilities/movement/input_lag_test.tsc, turn_back.tsc; pass_interception/pass_interception.tsc; passing/basic_pass/late_pass_bug.tsc; total 1.218 .tsc no pacote 2. Não rodados. Conceito: cenários mínimos reproduzíveis.
- assets_install_time_3: player_constructor (7.357 entradas), stadiums (842), equipment (491), training_challenges (95). Conceito: modularidade, níveis de detalhe, torcida reativa. Não reutilizar geometria ou dados de identidade.
- assets/ufl_client/sound/ (21 entradas) inclui bancos separados match, voiceover, music e main_ui. Conceito: áudio contextual original.
## Auditoria do Quadra 90
Base 0.1.5: match_model.gd já implementa regras, formação, pressão/cobertura, stamina, trajetória e recepção, passe, desarme, impedimento e reposições. progress_ball mantém bola próxima ao anchor à frente do atleta; precisa evoluir para contatos discretos sem quebrar regras. choose_pressers usa distância e histerese; evoluir para tempo de chegada. touch_input.gd/main.gd registram semântica de parte dos comandos no toque, mas precisam cancelar toque/hold/queue em mudanças incompatíveis. visual_017.py preserva modelo de partida e usa câmera com distância mínima 26 m, FOV 42°, yaw ±16°, distância máxima não limitada; proposta prioriza bola e indicador fora de quadro. Workflow gera APK em alterações de scripts visual_016/017, godot/** e outros caminhos; manter pesquisa em docs.
## Projeto independente / critérios de aceite
P0: controle e câmera, P1: movimento e bola, P2: visual humano e ambiente, P3: tática avançada e apresentação. P0/P1/P2 podem ser desenvolvidos em paralelo com interfaces claras. A prioridade visual continua alta.
| Módulo | Proposta | Teste de aceite |
|---|---|---|
| Identidade | corpo esquelético e variações próprias, kit modular | licença/procedência e ausência de nomes/rostos reais; render em três distâncias |
| Locomoção | aceleração, frenagem, mudança de direção, pé de apoio | simetria, pé sem deslize perceptível, reversão 180° |
| Condução | janela de toque e bola livre entre contatos | curva, sprint, perda legítima, bola nunca teleporta |
| Passe | previsão de recepção e risco de interceptação | passe curto/longo/em profundidade, pressão, pé não dominante |
| Chute | preparação, contato, balanço e recuperação | contato sincronizado, direção, potência, rebote |
| Defesa | contenção, desarme em pé, carrinho, segundo defensor | bola primeiro/falta, recuperação, cobertura, sem desarme garantido |
| IA | valor de ação, chegada, espaço, corredores e cobertura | 22 atletas, sem enxame, manutenção de posições, troca de posse |
| Goleiro | trajetória, tempo disponível, alcance, agarrar/espalmar | chutes cruzados, rasteiros, altos e pênaltis |
| Regras | preservar fonte de verdade da partida | impedimento, mão do goleiro, dois toques, faltas e substituição |
| Reposição | HUD e câmera para lateral, escanteio, falta, pênalti, tiro de meta e saída | execução válida, cancelamento do gesto ao mudar estado |
| HUD | ataques/defesas/bola dividida/apoio, toque contextual travado | multitouch, perda de posse, pausa e toque cancelado |
| Câmera | prioridade à bola, zoom limitado e indicador do atleta fora de quadro | 3 proporções, yaw, cruzamento, passes longos, sem alteração da simulação |
| Jogadores 3D | malha deformável, esqueleto, animação, materiais | silhouette, joelho/cotovelo, mãos/pés, LOD e 22 instâncias |
| Gramado | textura macro/micro, linhas, brilho e geometria distante simplificada | ausência de moiré, leitura da bola, custo GPU |
| Estádio/torcida | arquibancadas modulares e instâncias reativas | iluminação coerente, gols, sem marcas reais, custo de render |
| Apresentação | árbitro, bandeirinha, replay e comemorações | continuidade de placar/tempo e regras |
| Áudio | bancos originais de torcida, apito, bola, interface | mixagem por evento, sem clipping |
| Performance | presets, histerese e monitoramento de frames/temperatura | medição real em Android, 30/60 fps como metas, não promessa |
## Laboratório de referência
Criado separadamente em Python (quadra90_ufl_lab.py, entregue na conversa): 11 grupos de testes executados com êxito; 324 combinações de comandos/estados, 459 transições de estado, 2.187 combinações de câmera e 651 pares de posições para simetria/fadiga. Contém gate de input (18 estados), tempo de chegada com aceleração, escolha de interceptador, cobertura, framing 26–38 m provisório, indicador fora de quadro e histerese de qualidade. Valores são hipóteses próprias, não obtidos do UFL. Modelo estático de câmera não garante transições dinâmicas. Limiar de qualidade deve ser aplicado a janelas temporais reais, não a 3/12 frames isolados. A regra de cancelamento de comandos por epoch deve ser refinada em integração para não frustrar comandos intencionais. Interceptação ainda não considera velocidade inicial, direção corporal, colisões, passe aéreo ou o adversário. Não é teste Godot nem Android.
## Portões antes de nova exportação
1. Auditar as lacunas do UFL por categoria e registrar inferências; comparar referências visuais e tempos de ação por vídeo.
2. Integrar input e câmera em branch/laboratório, sem APK; preservar testes anteriores.
3. Criar atleta fictício articulado e ciclo de animação; renderizar de verdade, depois multiplicar em 22 atletas.
4. Validar bola, movimento, tática e estados em cenários determinísticos; medir CPU/GPU, memória e frame pacing em Android quando autorizado.
5. Concluir pesquisa UFL antes de incorporar eFootball como nova referência; não considerar inventário ou protótipo como validação de paridade comercial.
