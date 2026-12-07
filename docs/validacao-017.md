# 0.1.7 — critérios de aceitação da câmera

## Referência e limites
Revisão do estudo em docs/referencias-camera-017.md. Não usa imagens das transmissões como recursos do jogo.
A 0.1.6 permanece como checkpoint aprovado. A 0.1.7 é uma revisão de câmera, visibilidade e continuidade do estádio, ainda com atletas procedurais.

## Parâmetros
- Elevação 0,51 rad (29,22°); azimute limitado a ±16°; FOV vertical 42°.
- Distância mínima 26 m (29 m em reposições e 28 m em gol), margem de enquadramento de 74% da semilargura e 72% da semialtura.
- Antecipação da velocidade da bola: 0,24 s, limitada a 4 m, mais deslocamento longitudinal de até 3 m.
- Suavização exponencial: alvo 5/s, azimute 2,5/s, zoom 3,2/s. Expansão imediata se necessária para manter os sujeitos no quadro.
- Entrada de direção rotacionada por -azimute; visão tática conserva os eixos originais. Não muda a física de contato.
- Arquibancadas detrás dos gols com 10 fileiras, público em MultiMesh e iluminação/material do gramado ajustado.

## Pré-validação matemática independente
- 19.683 combinações estáticas de pares de posições e alturas da bola: nenhum dos pontos fora do frustum.
- 28.800 quadros de trajetórias sintéticas, incluindo deslocamentos abruptos intencionais, três aspectos (1,6; 16/9; 2,2) e passos 1/30, 1/60 e 1/120 s: nenhum dos pontos fora do frustum.
- Maior distância na simulação de estresse: 214,86 m; mediana 56,82 m. Este cenário extremo não representa uma partida normal. Refinar expansão excessiva mediante replay de partida real.
- Maior velocidade angular observada: 44,66°/s. Conferir conforto no aparelho.
- Altura central projetada de um atleta de 1,70 m, viewport 720p: 44,6 px a 32 m/27,5° (0.1.6); 54,2 px a 26 m/29,2° (0.1.7); 48,6 px em reposição a 29 m.

## Portas de validação
1. Materializar ZIP 0.1.5, visual_016.py, visual_017.py; verificar hashes dos arquivos protegidos.
2. Importar e executar todas as suites GDScript anteriores e visual_native_017.gd (9 critérios headless).
3. Executar o mesmo teste com viewport GL real (18 critérios, incluindo 9 capturas), rejeitar erros de script/shader.
4. Exportar APK e verificar assinatura. Não aprovar instalação, qualidade visual, latência ou desempenho antes de testar no celular.
5. Comparar capturas de meio-campo, ataque nos dois lados, reposições e bola parada com o estudo anterior.
6. Pendências independentes: modelos humanos detalhados, animação esquelética, HUD adaptativo a telas ultrawide, qualidade do público, estabilidade gráfica e aviso ObjectDB ao sair.

A revisão não incorpora modelos ou texturas externos. O APK só é considerado disponível após artefato confirmado pelo GitHub Actions.
