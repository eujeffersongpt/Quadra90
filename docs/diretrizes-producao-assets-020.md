# Quadra 90 — diretrizes de produção 0.2.0
Decisão editorial de projeto, 07/12/2026. Complementa pesquisa-ufl-020-ciclo-01.md. Não altera a versão jogável e não dispara a exportação Android.
## Referências e aquisição
- Usar UFL, DLS, FC Mobile e futuramente eFootball como referências de comportamento, eficiência e apresentação. Implementação independente de mecânicas e parâmetros; sem transplantar código, arquivos, modelos, animações ou texturas extraídos dos jogos.
- Adquirir assets genéricos de terceiros quando a licença específica permitir uso comercial, modificações, distribuição incorporada ao jogo e plataformas pretendidas. Verificar limites por assento, atribuição, redistribuição de fonte, dependências, direitos de imagem e restrições de marcas; preservar comprovantes. Preço não equivale a autorização. Não adquirir sem aprovação de orçamento.
- Identidade fictícia: rostos, nomes, clubes, escudos, kits, patrocinadores, competições e estádios próprios; não reproduzir deliberadamente a identidade de atletas reais. Estádios originais inspirados em tipologias arquitetônicas, ou modelos genéricos licenciados modificados. Alterar um asset proprietário extraído não torna seu uso autorizado.
- Manifesto de procedência por asset: identificador, autor/vendedor, URL, versão, licença, comprovante, permissões de modificação e distribuição, atribuição, limitações, plataforma, arquivos derivados e revisão. Não incluir fonte redistribuível em repositório sem permissão.
## Prioridades funcionais propostas
| Área | Evolução | Validação |
|---|---|---|
| HUD | ataque, defesa, bola dividida, reposição; layout editável; transparência; canhoto/destro | toque simultâneo, cancelamento por mudança de contexto, safe area |
| Joystick | fixo/flutuante, curva de resposta, zona morta, direção relativa à câmera | reversões, diagonais, multitouch, latência ponta a ponta no Android |
| Goleiro | posicionamento pelo ângulo de chute, tempo de chegada, preparação, impulsão, agarrar/espalmar e recuperação | 1x1, chute cruzado/alto/rasteiro, rebote, pênalti manual, sem teleporte |
| Gramado | materiais macro/micro, normal maps, linhas, faixas de corte e desgaste; reduzir detalhe distante | leitura da bola, ausência de cintilação, custo GPU |
| Torcida | instâncias, variações de cor/pose/ocupação, níveis de detalhe, reação a eventos com atraso variado | sem sincronização artificial, custo CPU/GPU, áudio coerente |
| Estádio | módulos de arquibancada, túneis, bancos, iluminação e corredores; identidade própria | visibilidade de câmeras, sombras, escala física, orçamento de render |
| Performance | perfis baixo/médio/alto; resolução interna, sombras, torcida, LOD e detalhe do gramado adaptáveis; histerese temporal | medir frame time, p95/p99, RAM, temperatura em aparelhos; metas 30/60 fps, não garantias |
| Animação | assets licenciados retargetados para esqueleto próprio; contato com bola e pé de apoio | sincronia, deformação, transições, sem deslize aparente |
| IA | decisão por espaço, risco, tempo de chegada, cobertura e atributos | cenários 11v11, equilíbrio, não retirar controle do usuário |
| Câmera | transmissão adaptativa, limites de zoom, câmeras dedicadas de reposição/replay | diferentes proporções, bola legível, input consistente, movimento suave |
## Sequência de produção
1. Definir contratos técnicos e inventário de ativos necessários, com metas de desempenho provisórias.
2. Avaliar um atleta fictício articulado e uma arena genérica licenciável; testar material e animações no Godot antes de multiplicar por 22.
3. Prototipar controles, goleiro, gramado, torcida e adaptação de qualidade de forma independente; preservar testes existentes.
4. Integrar e validar no motor; avaliar capturas reais e regressões. Não exportar outro APK até aprovação da fase visual.
5. Consolidar pesquisa UFL antes de estudar eFootball. Não declarar paridade com jogos comerciais sem medições.
Status: decisão de projeto e critérios de aceite; sem aquisição, integração, alteração de código jogável ou teste novo neste registro.
