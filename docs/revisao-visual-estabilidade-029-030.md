# 0.2.9 A / 0.3.0 A — qualidade e estabilidade
- Filtro de frequência média do gramado baseado em derivadas de tela para reduzir cintilação; não muda a câmera, a física ou a densidade.
- Duas fontes sonoras mono geradas por síntese original (chute e textura de torcida), verificadas quanto ao formato WAV e previstas para importação no motor. Não integradas à reprodução: falta auditar áudio existente, escutar, mixar, controlar volume e pausa. Não são amostras de torcida real.
- Telemetria mantém a fração restante do intervalo de amostragem.
- Novo teste de stress: duas cenas, 3600 ticks por cena, 7200 ticks totais previstos, comandos, reposições, posse, estados, invariantes numéricos, contagem de tentativas e tempo de processamento. Não são partidas completas, não medem GPU/Android ou latência toque-fóton. Três verificações previstas. Avisos ObjectDB e teste físico continuam bloqueadores de aceite final.
- APK não exportado; a rotina anterior android-020.yml ainda gera 0.2.0, não a revisão experimental. Necessário atualizar candidato somente após validação das fases e revisar identidade, assinatura, versão e conteúdo do pacote.
