# 0.3.0 D — movimento e candidato debug em Android
Base 030 C: run 48005738749 concluído com sucesso, incluindo auditoria específica de dois vazamentos de áudio. O teste anterior não substitui medição de RAM no aparelho.
- Sequência gráfica: 240 ticks, 48 imagens reais em 12 fps, câmera de jogo preservada. Arquivo MP4 para avaliação, não comprova naturalidade profissional.
- Candidato debug 0.3.0: inclui ARM64 e x86_64 para testar o mesmo arquivo no emulador API 35 e no aparelho ARM. Maior APK por incluir duas arquiteturas. Assinatura debug, pacote separado, sem publicação.
- Portões: regressão nativa, imagens, captura de atleta, sequência, auditoria específica, exportação, assinatura, identidade, emulador com KVM, menu, toque em cena 3 e 120 ticks reais. Som audível, controles físicos multitoque, fluidez, temperatura e partida completa em aparelho permanecem pendentes. Emulador sem áudio e GPU de software não representa desempenho real.
- Documentação oficial consultada: https://developer.android.com/studio/run/emulator-commandline ; https://docs.godotengine.org/en/stable/tutorials/export/exporting_for_android.html ; https://developer.android.com/games/engines/godot/godot-export?hl=en.
- Marcador de aprovação debug nesta revisão autoriza tentativa de compilação após testes, não lançamento final. Não alterar main.
