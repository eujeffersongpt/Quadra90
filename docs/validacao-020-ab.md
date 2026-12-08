# Quadra 90 0.2.0 — revisões experimentais A/B
Data local: 07/12/2026. Ramo dev/quadra90-020; main e checkpoint 0.1.7 preservados. Versão/export_presets continuam 0.1.7 no código materializado para evitar lançamento prematuro. 
## Referências e evidência
- UFL 16.6.1: reabertos os cinco APKs extraídos; 32.900 entradas. Confirmados arquivos grass3d.fx, shadow_fetch_pcf.h, free_zone_buff_layer_component.gcfg, team_pressing.gcfg, replay_camera_config.gcfg e input_lag_test.tsc. Nomes não demonstram algoritmos.
- FC Mobile: reaberto APK com 2.471 entradas. Confirmados deviceList.json, hair.fsh, standardAT.fsh, DynamicAssets. deviceList contém campos de resolução, escala e safe area. Não copiados arquivos/dados.
- eFootball: manifesto e inventário parcial reabertos; distribuição modular, biblioteca UE4 e ETC2 documentados. pad_it_0 e pad_it_1 atualmente truncados no ambiente; não alegar acesso a todos os CPK nem algoritmos de física/animação.
- DLS: XAPK atualmente truncado; inventário anterior é evidência histórica, não nova verificação integral. Não alegar recursos não confirmados.
## A (0da232d3f0b3145589f7e09ade67305abc925fd4)
HUD contextual, corrida, apoio defensivo, cancelamento de toque/ação pela mudança de posse, atleta, reinício e mãos; joystick permanece. Seleção por chegada com velocidade projetada, aceleração, fadiga e disponibilidade; aproximação de bola livre de 0,25 s (não interceptação completa). Câmera com distância de 26–38 m em jogo, prioridade à bola e aviso de atleta fora de quadro; casos extremos podem causar reenquadramento abrupto. Requisito anterior de manter dois sujeitos afastados simultaneamente substituído deliberadamente; teste de 240 quadros passa a verificar bola e limite. Variação individual da torcida.
Run 47962626380, job 147128586241, artefato 16124980632: 97/97 asserções nativas com TOTAL, teste de integração também passou, 18/18 na renderização (inclui repetição de 9 testes e 9 capturas). 
## B (7cc63f7ba3271e508c4d058014db6d61161d24d1)
Goleiro: previsão por integração de trajetória livre com atrito, rotação aérea, quique e gravidade; posicionamento pelo ângulo; alcance dependente da reação; pose lateral de defesa. Não é animação de mergulho completa, nem pênalti manual.
Gramado: material próprio com macro/microvariação, antialias por derivadas, desgaste visual e três níveis de detalhe. Não há desgaste físico, grama 3D ou texturas externas.
Torcida: reação a proximidade de área e gol, densidade 52/78/100% com ordem distribuída, mesma posição de cabeça/corpo.
Qualidade: modo auto e fixo baixo/médio/alto no menu de pausa; EMA de frame time, janela de degradação 2 s e recuperação 8 s; altera detalhe do gramado, animação e contagem da torcida, não simulação. Não mede temperatura nem GPU diretamente; não valida FPS Android.
Run 47963157831, job 147130383770, artefato 16125005586: 111/111 asserções nativas com TOTAL, integração também passou, 18/18 renderização, 9 PNGs; ZIP baixado e CRC íntegro; validacao.json apk_status=not_run. Capturas de chute cruzado e escanteio inspecionadas. Mantém silhueta simplificada e arena procedural; não atingiu qualidade visual comercial. Aviso recorrente de 2 ObjectDB leaks no encerramento de alguns testes, já presente no baseline. Corrigir e medir em dispositivo.
## Prioridade de continuidade (não implementada)
1. Atleta fictício articulado com malha contínua, esqueleto, pesos e animações originais/licenciadas; validar uma instância e depois 22. Não adquirir sem orçamento aprovado.
2. LOD de atleta e torcida, iluminação e sombras, arquibancadas/arena fictícia coerente e detalhe de superfície. Melhorar proximidade e câmeras especiais de bola parada com leitura tática.
3. Ciclos corporais de locomoção, contato com a bola, passes, chute, desarme, drible, defesa e mergulho; separar decisão e animação e testar regras. 
4. IA tática por corredores, antecipação e cobertura, escolha de recepção por trajetória completa; apoio defensivo sem recuperação garantida.
5. Pênalti com controle do goleiro, falta/escanteio com mira, HUD configurável e safe areas. Interface atualmente fixa 1280x720.
6. Desempenho Android: frame pacing, p95/p99, memória e temperatura; metas 30/60 fps sem garantia. Corrigir leaks antes de liberação.
Nenhum asset proprietário incorporado; nenhum APK gerado; nenhuma compra efetuada.
