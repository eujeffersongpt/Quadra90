# Revisão de jogabilidade 0.2.1
Feedback físico de 07/12/2026: câmera aprovada; direção, corrida, salto do goleiro e chute reprovados pelo jogador. Captura mostra aviso ATLETA FORA com a bola no meio-campo. Prioridade: experiência jogável, não acabamento cosmético.
## Evidência das referências
Pacotes UFL reabertos: assets_install_time_2.apk contém footballer_switch_weights.gcfg, input_lag_test.tsc, 392 entradas motion_params_solver, one_touch_shot_buff_layer_component.gcfg e bases de locomoção do goleiro. Os nomes orientam a decomposição do problema; algoritmos e parâmetros não foram recuperados. FC Mobile: APK reaberto com 2471 entradas. eFootball pad_it_0/1 e DLS XAPK não puderam ser reabertos integralmente (arquivo ZIP inválido no ambiente atual). Usar comportamento observado e não alegar reprodução exata de código. Nenhum recurso proprietário.
## 021 A
- Câmera de transmissão preservada. Apenas conversão do joystick pelo referencial real da câmera (não sua posição/zoom/FOV).
- Seleção automática em posse e quando atleta está muito distante; troca manual tem proteção temporária; sem direcionar automaticamente a corrida do atleta selecionado.
- Corrida explícita, separada do joystick, dedo independente de chute. Aceleração, frenagem e mudança de direção recalibradas; passadas orientadas pela velocidade local.
- Finalização normal orientada à meta com escolha de região, velocidade antiga 14+14,2*p, elevação progressiva por potência, leve efeito, penalidade de orientação e fadiga. Não altera mira de bolas paradas. Não é gol garantido.
- Goleiro mantém orientação para bola, deslocamento lateral curto, não soma duas inclinações do corpo, encaixe sem mergulho desnecessário. Poses ainda procedurais.
- Run 47969987286: 14/14 verificações novas, 168/168 acumuladas e 24/24 verificações gráficas. Nenhuma exportação.
## 021 B
- Chute/passe preparado antes do contato (0,12/0,075 s em posse; 0,06 s na recepção), janela de espera de primeira de 0,65 s. Cancelamento por perda de posse, mudança de atleta, pausa e expiração. Testes próprios. Execução 47970210626 (consultar resultado).
## Aceite que falta
Avaliar gravação real de jogo em Android: corrida diagonal e mudanças de 180 graus, joystick solto e retomada, chute curto/médio/forte de 12–25 m, passe de primeira sob pressão, goleiro frente a chutes rasteiros e altos, seleção após perda/recuperação. Reprovação em naturalidade ou sensação de controle impede declarar mecânicas aprovadas. Os números de testes não substituem essa avaliação. Animações de captura de movimento ou clipes próprios/licenciados continuam como opção de maior qualidade; não copiar clipes dos concorrentes. A câmera está aprovada pelo usuário, não retunar sem motivo.