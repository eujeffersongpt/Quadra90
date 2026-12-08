# Quadra 90 — passagem do editor para o teste Android

O ZIP de diagnóstico contém o projeto-fonte, não um APK. Preserve a revisão e o hash de cada artefato. Não confunda os testes portáveis com a aprovação do editor, do emulador ou do celular.

## Editor autorizado

1. Abra a revisão empacotada com a versão indicada em ProjectSettings/ProjectVersion.txt, em ambiente Unity licenciado com Android Build Support, SDK, NDK e OpenJDK. No Windows, ABRIR-UNITY.cmd ajuda a localizar o editor instalado.
2. Siga README-PRIMEIRA-IMPORTACAO.md: configure URP e Input System, confira os três GLB importados, gere a cena e rode o smoke pelo menu Quadra 90 > Android.
3. Faça uma partida completa com o HUD. Confira corrida e virada junto à linha, comando durante troca de atleta, reposição curta do goleiro, câmera e resposta de áudio. No apito final, escolha Desafio, confirme que o placar volta a zero e inicie outra partida. Feche e reabra o jogo para conferir se o aparelho mantém a escolha. Registre log e imagens; os testes de C# não validam a tela nem o toque.
4. Use apenas o APK gerado pela revisão aprovada. Se tiver editado a cena ou os recursos, rode o smoke novamente. Preserve NativeEvidence/editor-smoke.json, Editor.log e o .sha256 exportado.

## Emulador, sem internet

- Antes da instalação, use verify_apk.py com as ferramentas Android SDK para conferir assinatura, identificador, versão, arquiteturas e checksum. Instale o mesmo arquivo novo que será entregue. Não substitua por um ZIP ou pelo APK Godot.
- Em uma instalação limpa, desligue Wi-Fi e dados antes da primeira abertura. Abra, termine a primeira partida, jogue a revanche e confirme que o jogo abre de novo com a preferência salva. Teste pausa e retomada durante a partida. Guarde o hash do APK, modelo/API do emulador, captura do placar e logs de erros.
- Se travar, perder comandos ou exigir conexão, o APK continua diagnóstico. Não publique nem peça teste físico antes de corrigir e refazer a execução.

## Celular real

Só entregue o candidato depois dos passos acima. No aparelho, confirme resposta ao toque, estabilidade dos quadros, aquecimento e naturalidade das jogadas. Não use o emulador como prova de desempenho físico. Não há cobrança ou limite de partidas no candidato de jogabilidade.
