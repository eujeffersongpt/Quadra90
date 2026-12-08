# 0.3.1 — substituir o protótipo humano e reutilizar animações licenciadas

UFL como referência de comportamento, eFootball para contato e transições, FC Mobile/DLS para legibilidade e resposta mobile. Não extrair arquivos proprietários. Câmera e motor de partida 0.3.0 preservados até aprovação de integração. Laboratório separado, não exporta APK.

## Primeiro recurso verificável
KinemIQ Free Game Animations, exportação GLB, 35 animações e manequim de teste em rig de 66 ossos, derivados de Quaternius, CC0. Fonte https://huggingface.co/datasets/Kinemiq/free-game-animations/blob/main/README.md ; revisão 6a6edb571a1be3441d777298aa0e6eb078228d94 ; checksum SHA-256 registrado no audit.py. Download e importação nativa automatizados. Manequim não é modelo final, nem pacote de futebol completo. Não afirmar motion capture para esses 35 clips sem evidência.

## Produção
- Corpo realista: avaliar MakeHuman/MPFB core CC0 (https://static.makehumancommunity.org/about/license.html); malha completa, mãos, pescoço, roupas próprias e LOD. Não usar manequim estilizado como entrega final.
- Retarget: mapear esqueleto humanoide, corrigir eixo, escala, pose de repouso, pés e root motion. Animações in-place e velocidade orientada pela simulação, não deslocar duas vezes.
- Futebol específico: avaliar clipes autorizados de passe, chute, desarme, condução e goleiro; Mixamo (https://helpx.adobe.com/creative-cloud/faq/mixamo-faq.html) admite jogo comercial, porém revisar distribuição de arquivos-fonte. Avaliar pacotes especializados, sem compras sem aprovação.
- Referência UFL https://uflgame.com/ufl-season-26-27/ e https://uflgame.com/update-notes-0-74/ : recepção contextual, resposta após domínio, seleção rápida de animação de chute. Implementação independente.
- Gate: importar e executar clipes em Godot, validar corpo vestido em plano próximo, pé de apoio, contato com bola, transição caminhada/corrida/freada, 22 atletas na câmera de transmissão, regressão e Android. Não declarar paridade comercial antes de testes comparativos.

Estado: laboratório de importação implementado; modelo final, retarget para partida, clipes específicos e testes visuais ainda não concluídos.
