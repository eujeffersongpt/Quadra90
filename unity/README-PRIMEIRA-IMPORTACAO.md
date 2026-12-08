# Quadra 90 — primeira importação Unity

**Projeto-fonte de diagnóstico. Não é APK, nem versão pronta para jogar.**
O pacote contém os scripts do projeto, os três modelos GLB derivados e auditados, os relatórios de testes e os registros de procedência. Nenhum editor Unity foi executado na CI que gerou este arquivo.

## Preparação no computador autorizado
1. Extraia o ZIP para uma pasta de trabalho, sem sobrepor o projeto Godot.
2. No Unity Hub, confirme a licença apropriada (Personal se elegível) e instale o editor indicado em ProjectSettings/ProjectVersion.txt, com Android Build Support, Android SDK & NDK Tools e OpenJDK. Não é necessário comprar licença para esta etapa se elegível.
3. Abra a pasta Quadra90-Unity como projeto existente. Aguarde a resolução dos pacotes. Guarde o primeiro log de importação e não ignore erros.
4. Crie um URP Asset com Universal Renderer e atribua nas configurações Graphics e Quality. Habilite o Input System nas configurações Player; reinicie se solicitado.
5. Os três GLB estão em Assets/Quadra90/Imported. Confirme o importador glTFast, animações não-Legacy, nomes dos clipes e skinned meshes. Se necessário ajuste as opções de importação, sem renomear os ossos.
6. Mude a plataforma ativa para Android. Gere a cena pelo menu Quadra 90 > Create diagnostic match (U0.4 B). Depois use Quadra 90 > Android > 1 - Configure diagnostic target.
7. Execute 2 - Run editor smoke. Não exporte se houver erros. O log deve conter Q90_EDITOR_SMOKE_PASS. Execute 3 - Export verified diagnostic APK apenas após a aprovação, no mesmo estado do projeto.

## Validação
O arquivo gerado pelo menu será um APK de diagnóstico separado do Godot, não a U1.0. Envie o Editor.log ou a mensagem de erro para análise se houver bloqueio. A ferramenta AssetTools/verify_apk.py verifica assinatura, arquitetura e identificador de um APK que realmente exista, usando as ferramentas Android SDK. Emulação e teste físico permanecem etapas distintas.
Os relatórios Evidence/manifest.json e Evidence/SHA256.json registram a revisão e a integridade dos arquivos. As animações e modelos ainda não foram importados nem validados visualmente no Unity. Uniformes, qualidade da malha, contato real pé-bola e desempenho são pontos de inspeção obrigatória.

Consulte docs/unity-u09a.md e docs/adr/001-engine-selection.md para a arquitetura e limites. Não inclua credenciais, arquivos de licença ou chaves privadas no repositório. Nenhum serviço pago foi contratado.

## Revisão U0.9 C
Inclui o recuo ao goleiro (U0.3 F), controle independente de três toques (U0.6 B) e ciclo de dois tempos com troca de lado (U0.3 G). O relógio de diagnóstico representa 90 minutos em seis minutos de bola em jogo; sem acréscimos regulamentares. A prova de regressão no ZIP corresponde ao commit empacotado, não a uma compilação no editor Unity.

## Revisão U0.9 D
Acrescenta transferência de controle por recepção real (U0.6 C), colisão varrida da bola livre com postes/travessão (U0.3 H) e bloqueio de retomada com as mãos pelo mesmo goleiro (U0.3 I). Os relatórios exigem as três regressões. Ainda não há validação de cena no editor, emulação Unity Android ou APK Unity. Colisão com a rede, bola conduzida contra a trave e duração máxima da posse com as mãos seguem pendentes.

## Revisão U0.9 E — fluxo nativo consolidado
Inclui comandos de primeira (U0.6 D) e oito efeitos sonoros procedurais (U0.7 B). No Windows, ABRIR-UNITY.cmd localiza o editor indicado em ProjectVersion.txt, verifica a presença do módulo Android e abre o projeto com destino Android, sem instalar software ou ativar licença. Se necessário, passe o caminho completo de Unity.exe como argumento. Após configurar URP/Input System, importar as malhas e criar a cena, o menu Quadra 90 > Android > 4 - Smoke and export diagnostic APK encadeia a configuração, o smoke e a exportação apenas se a prova permanecer válida ao sair do Play Mode. O smoke exige pelo menos um chute confirmado e áudio acionado, além dos 22 rigs, 600 ticks e bola visível. NativeEvidence/editor-smoke.json registra o resultado; NativeEvidence/Editor.log é produzido pelo launcher. Não é uma inspeção visual ou acústica e o launcher/editor ainda não foram executados nesta CI. Não compartilhe credenciais ou arquivos de licença.
