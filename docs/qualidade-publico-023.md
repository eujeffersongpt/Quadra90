# Quadra 90 — qualidade baseada nas dores dos jogadores (07/12/2026)

Amostra qualitativa não representativa; relatos não comprovam manipulação deliberada nem incidência estatística. Referências de comportamento, não código/recursos proprietários.

## Evidência consultada
- eFootball, 05/12: https://www.reddit.com/r/eFootball/comments/1ydlqbp/what_is_actually_going_on/ — atraso, direção, domínio, marcação. Histórico oficial: https://www.konami.com/efootball/en/page/v5/versioninfo_v5-00.
- FC Mobile: https://forums.ea.com/discussions/fc-mobile-bug-reports-en/bug-report-persistent-gameplay-issues-passing-switching--network-sync/13901693 — passe, troca, rede; https://forums.ea.com/discussions/fc-mobile-general-discussion-en/fc-mobile-gameplay-issues-%E2%80%93-h2h--manager-mode-after-latest-update/13286898 — rebote, defesa, comandos.
- DLS: https://www.reddit.com/r/DreamLeagueSoccer/comments/1rktjjy/dls26_gameplay_is_a_horrible_downgrade/ — troca; https://www.reddit.com/r/DreamLeagueSoccer/comments/1vj6f3b/how_to_fix_this_game_from_a_player_who_has_played/ — botão muda para desarme, monetização; https://www.reddit.com/r/DreamLeagueSoccer/comments/1yar3o9/updates_on_gameplay/ — recuperação do goleiro.
- UFL: https://www.reddit.com/r/UFLTheGame/comments/1x8iqig/ufl_needs_urgent_fixes_shooting_inconsistencies/ — finalizações, enfiadas, cruzamentos, troca; https://uflgame.com/update-notes-0-74/ — ajustes oficiais de recepção, troca e goleiro.

## Portões de qualidade
| ID | Critério | Cenários | Situação |
|---|---|---|---|
| Q01 | Resposta e intenção | diagonais, reversão, toque simultâneo, botão solto, comando durante troca de posse; medir latência de comando e contato | parcial 021–023 |
| Q02 | Locomoção | arranque, freada, giro, apoio plantar, caminhada, corrida e mudança de ritmo; gravação de malha em movimento | 023 A experimental |
| Q03 | Passe e domínio | destinatário, direção, potência, aproximação, interceptação, recepção orientada e sob pressão | parcial 022 |
| Q04 | Troca | bola aérea/dividida, cruzamento, ameaça defensiva, escolha manual, atleta impedido, goleiro não acionado inadvertidamente | parcial 022 C |
| Q05 | Finalização | curto/médio/forte, 1x1, colocado, rasteiro, cabeça, voleio, contato corporal e pé-bola | parcial |
| Q06 | Goleiro | preparação, recolha, salto, impulso, espalmada livre, queda, reposição rápida e recuperação | parcial |
| Q07 | Disputa e árbitro | desarme legal, falta, cartão, vantagem, sem mudança de chute para carrinho involuntária | pendente |
| Q08 | IA e equilíbrio | coberturas, marcação de corrida, segunda bola, linhas de passe, pressão, fadiga simétrica, testes contra spam de cruzamento/enfiada | pendente |
| Q09 | Integridade | sementes reproduzíveis, equipes espelhadas, nenhuma vantagem por placar/pagamento, sem rebote dirigido artificialmente; revisar regras e aleatoriedade | pendente |
| Q10 | Estabilidade | partidas longas, pausa/retorno, app em segundo plano, memória, travamentos, repetição de comandos, testes em Android real | pendente |
| Q11 | Rede futura | latência, perda, reconexão, sincronização, validação de ações e anti-cheat; não confundir offline e online | não implementado |
| Q12 | Produto | acessibilidade, controles personalizáveis, treino, dificuldade, progressão sem vantagem comprada; sem compras sem autorização | parcial/decisão de projeto |

## 0.2.3 A
Transição contínua de amplitude da passada, desaceleração visual, perfil de elevação original suavizado e reset após reposição. Dez verificações novas previstas. Não altera câmera ou física do jogador. Ainda procedural, não mocap; depende da execução nativa e avaliação visual em movimento. Não gerar APK novo apenas por passar regressão. Preservar 0.2.0 de teste e main.
