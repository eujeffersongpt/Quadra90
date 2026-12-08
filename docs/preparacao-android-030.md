# Candidato Android 0.3.0 — preparação, não exportação
A receita .github/workflows/android-030.yml conserva a cadeia de testes nativos e gráficos, exportação debug e verificação de assinatura e identidade. Materializa o desenvolvimento até research_030b.py em sequência, utiliza Godot 4.7.2 e SDK 35 conforme receita anterior. O script release_030.py define versão 0.3.0, código 30 e pacote separado com.quadra90.prototype.test030. O APK anterior permanece preservado.
## Portões antes de disparar a receita
- Corrigir ou caracterizar os avisos ObjectDB com diagnóstico verboso; não confundir aviso de encerramento e vazamento crescente em execução.
- Avaliar simulações prolongadas, regressão dos controles, disponibilidade e repetibilidade.
- Revisar áudio integrado, animações em movimento e critérios de jogo. Atualizar a receita para incluir qualquer revisão posterior a research_030b.py.
- Não declarar release comercial: candidato debug somente, instalação física necessária. Gerar marcador release/approve-030.txt com conteúdo APPROVE_DEBUG_CANDIDATE_030 apenas quando a decisão de exportar o candidato estiver registrada. O marcador não foi criado neste commit.
- Após exportação, conferir SHA-256, identidade, assinatura, capturas e logs; executar teste físico de controle, câmera, áudio, temperatura, estabilidade e partida. Não substituir main ou publicar na loja.
