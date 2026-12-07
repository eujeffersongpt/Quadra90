# Quadra 90 — referência de câmera (após 0.1.6)

Base observada: sete MP4 originais recuperados da biblioteca; amostragem de seis quadros por vídeo, não reprodução integral. Capturas reais do Godot 0.1.6: artefato 16070327459, execução 47844902542. Referências audiovisuais são material de estudo, não assets licenciados do jogo.

| Arquivo | Tempo do arquivo | Uso |
|---|---|---|
| 93517.mp4 | 05:31–05:40 | Transição ofensiva e espaço à frente |
| 93523.mp4 | 06:07,83; 07:52,92 | Transmissão de meio-campo e ataque perto da área |
| 93524.mp4 | 00:46,59; 01:17,65; 01:48,71 | Amplitude, perspectiva oblíqua, arquibancada e área |
| 93519.mp4 | 07:02–07:07 | Replay de finalização em campo reduzido, não câmera principal |
| 93522.mp4 | 01:49–01:59; 05:15–05:26 | Leitura corporal e drible |
| 93530.mp4 | 00:04–00:17 | Reposição lateral, referência corporal |
| 93533.mp4 | 00:25; 03:48 | Enquadramentos de bolas paradas |

## Diagnóstico

A 0.1.6 já tem perspectiva de transmissão. No quadro cena_0, o jogador selecionado mede visualmente cerca de 45 pixels em 720p; no quadro cena_3, a câmera permanece lateral e o enquadramento não gira em direção ao gol. As linhas e o gramado dão profundidade, mas o público ainda tem repetição geométrica e os jogadores têm silhuetas simplificadas. O objetivo conceitual anterior não é uma captura do motor.

## Próxima revisão proposta: 0.1.7

- Padrão de transmissão: câmera lateral com rotação horizontal gradual para acompanhar o ataque; começar com limite de 12–16 graus, sem inversão de sentido.
- Propor elevação inicial de 26–32 graus e distância de 26–32 m, FOV vertical 40–44 graus; estes são parâmetros de ensaio, não medidas das lentes reais.
- Enquadrar antecipadamente o corredor de ataque sem perder atleta e bola; abrir suavemente em passes longos.
- Meta de legibilidade no centro: aproximadamente 50–65 px de altura de jogador em 720p, sem alterar a escala física.
- Recalcular a projeção para o aspecto efetivo do viewport; verificar joystick em coordenadas da câmera ou preservar orientação sem ambiguidade.
- Manter visão tática opcional; ângulos próximos apenas durante interrupções/replays.
- Capturar meio-campo, ataque nos dois lados, inversão de jogo, lateral, escanteio, falta e pênalti. Testar transições e o enquadramento no celular em 16:9 e telas alongadas.
- Estádio com continuidade atrás dos gols, público mais variado, materiais de uniforme e modelos humanos articulados como evolução gráfica separada.

Ainda não implementado nem validado na 0.1.7. Não copiar logotipos, frames ou transmissões como assets.
