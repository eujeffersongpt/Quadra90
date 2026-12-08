# 0.2.6–0.2.8 A: revisão incremental
- Goleiro: altura do contato reduz segurança do encaixe; extensão lateral amplia recuperação, curva de pose com sustentação e retorno. Não há salto/contato anatômico novo.
- Desarme: teto absoluto de alcance mesmo com atributo elevado; arbitragem existente preservada. Falta revisão de faltas, vantagem, cartões e contato corporal.
- IA: prevê disponibilidade após recuperação para evitar escolher atleta ainda indisponível. Falta cobertura coletiva, marcação e balanceamento de padrões repetidos.
- Sete testes previstos. Não declarar fases concluídas. Sem alterações na câmera ou exportação APK.

Regressão 47974902248: 6/7 novos testes, falha na interceptação durante recuperação. Revisão: usar máximo entre disponibilidade e custo de chegada como limite inferior, evitando somar recuperação potencialmente já contabilizada; imprimir custo para diagnóstico e comparar ETA com tolerância. Ainda não substitui um modelo completo de chegada pós-recuperação. Revalidar antes de aceite.
