# Quadra 90: futebol offline primeiro

Decisão de Jefferson em 08/12/2026: o foco é jogar contra a máquina sem depender de internet. Use mecânicas de mercado como referência observável e escreva a implementação do Quadra 90 do zero ou sobre código nosso. Não reutilize uniformes, rostos, estádios, marcas ou animações comerciais.

## O que a amostra sugere

- [UFL Mobile](https://play.google.com/store/apps/details?gl=us&hl=en&id=com.xten.ufl): relatos citam giro e controle de bola. Comparar desaceleração, primeira passada e condução sob pressão. Não atribuir ao servidor algo que ocorre contra a máquina.
- [Dream League Soccer](https://play.google.com/store/apps/details/Dream_League_Soccer_2022?hl=en-US&id=com.firsttouchgames.dls7): há pedidos de botões configuráveis e relatos de troca de atleta lenta. [A desenvolvedora documenta](https://support.ftgames.com/hc/en-us/articles/360004034498-Why-does-the-app-require-a-connection-to-play) partidas de exibição sem conexão, mas dependência de conexão em outras áreas. O requisito do Quadra 90 é a experiência principal, não apenas um amistoso, permanecer utilizável offline.
- [EA FC Mobile](https://play.google.com/store/apps/details/EA_SPORTS_FC_Mobile_%E8%B6%B3%E7%90%83?hl=en_US&id=com.ea.gp.fifamobile): relatos de decisões aparentemente arbitrárias da máquina são uma pista de percepção, não prova de manipulação. Prefira dificuldade por decisões e tempo de reação, sem multiplicadores secretos de física ou atributos.
- [eFootball](https://play.google.com/store/apps/details?hl=in&id=jp.konami.pesam): há pedido de liga offline. [A Konami documenta modos contra IA](https://www.konami.com/efootball/en-us/page/2024/versioninfo_v3-20); jogo contra IA não comprova ausência de requisitos de conexão.

Comentários selecionados, não levantamento representativo nem medição comparativa.

## Ordem de entrega

1. Amistoso 11×11 contra a máquina: abrir a frio, iniciar, pausar, retomar e terminar em modo avião, sem conta obrigatória, anúncios obrigatórios, download adicional ou servidor.
2. Controles: direção e corrida responsivas, troca previsível, layout e tamanho ajustáveis, configuração preservada localmente após fechar o jogo.
3. Dificuldade transparente: melhorar leitura e tempo de decisão da máquina sem mudar física, força de chute ou velocidade às escondidas. O núcleo desta revisão diferencia o tempo de decisão de passe adversário em três perfis; menu, salvamento dessas opções e avaliação da sensação em partida ainda estão pendentes.
4. Liga local: começar por calendário, tabela e salvamento local confiável depois de acertar a partida. Não entregar liga longa antes de a partida curta valer ser repetida.

Critérios de entrega para o celular: [APK de teste jogável](unity-criterios-apk-de-teste.md).

## Por que voltar amanhã

A retenção deve vir da partida e da liga, não de punição por faltar um dia. Primeiro prove que o amistoso dá vontade de jogar de novo. Depois, experimente uma temporada curta com calendário local, tabela e adversários que joguem de maneiras reconhecíveis: pressão alta, bloco baixo e contra-ataque. O jogador deve poder fechar o app, voltar direto à próxima rodada e jogar à vontade sem rede, energia ou obrigação diária.

**Teste de produto, após a aprovação do APK:** observe se o jogador consegue começar sem ajuda, se escolhe jogar uma segunda partida sem incentivo e o que o faria voltar em outro dia. Pergunte onde o jogo perdeu graça e qual adversário pareceu diferente. Registre respostas voluntárias e conclua apenas o que a amostra permite; não adicione rastreamento obrigatório para medir um jogo offline.

**Renda é uma etapa separada:** a primeira hipótese a avaliar, depois que a partida gerar vontade de voltar, é cobrar uma vez por conteúdo opcional de qualidade, como uma expansão de liga ou de personalização fictícia. Não cobrar para ter vantagem na partida, não colocar anúncios interrompendo jogo, nem prender a liga principal à internet ou a uma assinatura. Nada de implementar cobrança, definir preço ou publicar em loja nesta etapa.

**Hipótese proposta por Jefferson em 08/12/2026:** oferecer de três a cinco partidas grátis e depois apresentar a opção de desbloqueio por compra única, com R$ 9,90 como ponto de partida para o Brasil. Começar avaliando cinco partidas; comparar com três só se ajudar a decidir. Mostrar o modelo antes da primeira partida e fazer a oferta fora de campo, depois do apito final. Manter progresso local e, uma vez feito o desbloqueio, não exigir conexão para jogar. Definir o que continua grátis e o que é desbloqueado antes de implementar. Valor, quantidade de partidas e modelo final não foram validados; não configurar cobrança nem publicar agora.
