# Quadra 90 — quando um APK vale o teste no celular

Decisão editorial do projeto, 08/12/2026: a prioridade é a partida ser boa de jogar, não gerar um APK depressa. Em caso de dúvida, corrija antes de pedir que Jefferson instale. Este documento complementa [ADR-001](adr/001-engine-selection.md); não substitui sua decisão sobre o motor. Godot 0.4.0 permanece como referência preservada. As etapas abaixo descrevem o que deve ser verificado, não um resultado já aprovado.

## 1. Núcleo e regressão, sem Unity

- Simular uma partida 11 contra 11 completa: início, dois tempos, mudança de lado, encerramento, reinícios e placar coerentes. Registrar a revisão e a semente.
- Verificar em cenários reproduzíveis corrida e mudança de direção, recepção, passe antecipado, chute de primeira e carregado, troca de jogador, desarme e goleiro. Confirmar que os comandos não vazam para outro atleta após troca, pausa ou perda da posse.
- Regressões de física, câmera e regras devem passar antes de empacotar o projeto. Corrigir a jogada que falhou antes de aumentar a contagem de testes.

## 2. Editor Unity licenciado, sem celular

- Importar a revisão exata, abrir e jogar uma partida completa. Registrar imagem da câmera de transmissão e sequência curta mostrando corrida, giro, chute, defesa e troca de jogador; comparar o enquadramento com o Godot aprovado.
- Inspecionar os 22 atletas, uniformes distinguíveis, contato do pé com a bola, apoio nas mudanças de direção e recuperação do goleiro. Se houver deslizamento, salto sem relação com a jogada ou perda de enquadramento recorrente, voltar para correção. Ouvir apito, chutes, defesas e torcida numa partida, não só confirmar que um evento de áudio disparou.
- Guardar log e relatório do smoke da revisão. O smoke atual é de diagnóstico: não substitui a partida completa nem a inspeção visual e acústica.

## 3. APK de diagnóstico e emulador Android

- Exportar do projeto inspecionado em ambiente licenciado com suporte Android. Verificar arquivo, assinatura, identidade do pacote, versão, checksum e bibliotecas ARM64 e x86_64. Guardar revisão e hash junto da evidência.
- Instalar o mesmo arquivo no emulador, iniciar a frio, entrar em partida, pausar e retomar, repetir uma abertura e chegar ao encerramento. Verificar o encaixe dos controles na tela e guardar logs de falhas, imagens ou vídeo. Um lançamento bem-sucedido sozinho não aprova a partida.
- Só chamar de **candidato a teste físico** quando os passos anteriores estiverem verificados e não houver travamento, perda de controle recorrente ou regressão visual de câmera conhecida. Entregar apenas o APK correspondente às evidências. Se faltar editor ou emulação, manter o estado como diagnóstico ou bloqueado.

## 4. Celular real, depois da entrega do candidato

- Repetir as jogadas em toque real. Confirmar precisão ao combinar corrida, mira e chute, legibilidade dos controles e sensação de resposta.
- Comparar com o Godot no mesmo aparelho e nas condições do ADR: taxa de quadros, p95 do tempo por quadro, memória, aquecimento e latência de controle. Emulador não é evidência de desempenho térmico ou de resposta ao toque no aparelho.
- Separar candidato de versão aprovada. Só marcar teste físico como aprovado após analisar as evidências dessa execução.
