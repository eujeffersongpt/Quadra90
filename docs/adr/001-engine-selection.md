# ADR-001 — Escolha do motor de longo prazo do Quadra 90
Data: 2026-12-08
Estado: avaliação autorizada; migração definitiva não aprovada.
O projeto pertence ao usuário. Assistência técnica por IA; nenhuma compra, contratação ou transferência de propriedade autorizada por esta decisão.

## Decisão
Preservar Godot 0.4.0 RC C (b4195efce0cd25ed5dfff174be0adebbc70ea7be) e seu pipeline de Android. Avaliar Unity 6.3 LTS + URP em ramo independente. Não portar às cegas nem descartar o código aprovado. Separar núcleo de simulação, apresentação e adaptadores de entrada. A fase inicial pode ser implementada/testada em C# puro sem executar Unity.
## Infraestrutura e direitos
Documentação consultada em 2026-12-08:
- https://unity.com/releases/unity-6/support (6.3 LTS, suporte até dezembro de 2027)
- https://unity.com/legal/editor-terms-of-service/software (atualizado em 16/11/2026, seções 1, 2.5 e 2.8)
- https://unity.com/pages/license-compliance
Antes de instalar/ativar o editor ou iniciar CI Unity, confirmar plano elegível, autorização de uso e licença de máquina/automação aplicável. Não armazenar senhas ou licenças no repositório. Não contratar serviço pago sem autorização específica. Não reutilizar modelos, texturas, animações ou código extraídos de jogos comerciais. Reaproveitar apenas recursos próprios e licenças documentadas (ver docs/football-mocap-033a.md e assets/PROCEDENCIA.md).
## Critérios para decisão final
1. Reproduzir a câmera aprovada e a simulação 11x11, física, regras, comandos e estados de jogo.
2. Validar migração de GLB/rig/animações; medir contato do pé, continuidade e apoio, não apenas reprodução de clipes.
3. Uniformes de geometria própria, modelos fictícios e LOD, iluminação e torcida comparáveis.
4. Benchmark no mesmo aparelho físico, resolução e configuração equivalente, três sessões repetidas de 15 minutos, medindo FPS/p95 de frame time, memória, temperatura/thermal throttling e latência de controle. Metas iniciais de 60 FPS em aparelho alvo e 30 FPS no perfil mínimo; não garantidas.
5. Regressão de invariantes de jogo e exportação Android reproduzível; comparar APK, custo de operação e manutenção. Não migrar se não houver melhoria material ou infraestrutura sustentável.
## Base preservada
Godot 0.3.0 G: APK debug e emulação aprovados. Godot 0.4.0 RC C: execução https://github.com/eujeffersongpt/Quadra90/actions/runs/48066004098; exportação e assinatura verificadas, emulação ainda em andamento no momento da decisão.
Não há benchmark Unity nem APK Unity validado. A análise não autoriza afirmar superioridade gráfica ou comercial.
