# indicadores/ — Indicadores estatísticos (Modelagem Linear para Aprendizado de Máquina)

Aplica os métodos da GS de Modelagem Linear aos **atendimentos do totem**: probabilidade com a Normal, testes de hipótese Z, análise bivariada, regressão linear múltipla e regressão logística. Gera também os números simples do painel do gestor (taxa de resolução, tempo médio, nota média, temas mais procurados).

| Questão da GS | Aplicação na Central |
|---|---|
| 02 Probabilidade | P(tempo < média) e P(tempo > mediana) |
| 03 Testes de hipótese | média do tempo, α = 6% (n = 20) e α = 9% (n = 25) |
| 04 Bivariada | tempo de atendimento × tentativas |
| 05 Multivariada | nota ~ tempo + tentativas + confiança da busca |
| 06 Logística | resolveu (0/1) ~ confiança + tentativas + tempo |
| 07 Relatório | gráficos em `resultados/` |

> **Dados simulados.** O totem ainda não tem atendimentos reais, então `gerar_dados_simulados.py` cria 300 atendimentos sintéticos (`dados/atendimentos_simulados.csv`) só para desenvolver a análise. Na Fase 5 eles são trocados pelos registros anônimos do totem: só tempo, tentativas, confiança, nota e se resolveu, nunca dado pessoal. A entrega original de Modelagem Linear, com base pública real, não estava disponível na integração.

```bash
cd indicadores
python gerar_dados_simulados.py
python analise.py                       # ou: python analise.py outra_base.csv
python -m pytest tests -q
```
