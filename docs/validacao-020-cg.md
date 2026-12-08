# Quadra 90 0.2.0 — candidato de teste
Branch dev/quadra90-020; main 0.1.7 preservada.

## Sequência reproduzível
Descompactar Quadra_90_0.1.5_Preparacao_Android.zip; executar visual_016.py, visual_017.py, research_020.py, research_020b.py, research_020c.py, research_020d.py, research_020e.py, research_020f.py, research_020g.py nessa ordem. Validar_e_Exportar.py executa importação, regressões nativas e smoke test. O workflow lab-020.yml também renderiza cenas e atleta aproximado. release_020.py identifica a versão e o pacote de teste; android-020.yml valida antes de exportar e verifica assinatura, identidade e SHA-256.

## Mudanças C–G
C: 22 malhas articuladas e 13 ossos por atleta, anatomia procedural, passadas e sombras, estrutura de arena.
D: integração da trajetória livre, efeito com decaimento, contato varrido, condução em impulsos, previsão de interceptação e risco de passe.
E: controles persistentes e espelháveis, tamanho, opacidade, sensibilidade; HUD adaptativo, mira em bolas paradas, efeito, direção de defesa de pênalti e câmeras especiais.
F: cabeça fictícia baseada em malha genérica MakeHuman CC0 (ver assets/PROCEDENCIA.md), LOD 7139/3076 triângulos no atleta testado, bola geométrica, segundo anel, 16 lotes de torcida, sombras por qualidade.
G: carrinho e recuperação, pose corporal de mergulho/carrinho, busca de espaço em apoio, escalas 3D .72/.85/1.0, amostras de desempenho por segundo.

## Evidência
C: run 47964640934; D: 47965188618; E: 47966569785; F: 47966658505; G: 47967500302. Conferir resultados e artefatos de cada execução. Candidato Android: run 47967622571.
Nenhum recurso proprietário dos jogos de referência foi incorporado. Não houve compra. A geometria licenciada é genérica; nenhum atleta real ou marca oficial.

## Aceite em aparelho físico
APK ARM64 de teste, pacote com.quadra90.prototype.test020, separado da versão estável. Assinatura debug, não de produção. Testar instalação, iniciar partida, realizar passes/chutes, pênalti, falta, carrinho, replay, troca de câmera, controles destro/canhoto, perfis de qualidade e duração de pelo menos 10 min. Pausa > Salvar diagnóstico; com depuração USB autorizada, extrair por adb exec-out run-as com.quadra90.prototype.test020 cat files/quadra90_diagnostics.json (o caminho pode variar; verificar diretório files com run-as). Relatório contém intervalos entre quadros, fila de comandos, FPS/CPU/contadores de renderização e escala; não mede temperatura, tempo real da GPU ou toque-a-fóton. Não afirmar 60 FPS ou compatibilidade antes de medir.

## Limites
Capturas executadas por software no Linux não equivalem à GPU Android. O acabamento anatômico, uniforme, arena, torcida e animação ainda é estilizado; não representa qualidade comercial dos jogos de referência. As poses são procedurais e os contatos são aproximados. Os avisos ObjectDB devem ser investigados; não foram considerados erros fatais pelos testes anteriores. APK candidato não equivale a produto final ou publicação em loja. 
