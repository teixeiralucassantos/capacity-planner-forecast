# Capacity Planner Forecast

Projeta quando um recurso (uso de disco, numero de linhas em uma
tabela, contagem de conexoes) vai atingir um limite de capacidade,
ajustando uma regressao linear simples sobre o historico de amostras —
a tecnica basica por tras de alertas como "o disco X vai encher em
aproximadamente 12 dias no ritmo atual de crescimento".

## Funcionalidades

- `add_sample(timestamp, usage)`: adiciona uma amostra historica de uso.
- `growth_rate_per_day()`: taxa de crescimento estimada (unidades de
  uso por dia), via ajuste de minimos quadrados.
- `forecast_usage_at(timestamp)`: projeta o uso esperado em um timestamp
  futuro.
- `days_until_threshold(limite, a_partir_de=None)`: quantos dias faltam
  ate o uso projetado atingir `limite`; retorna `0.0` se o limite ja foi
  ultrapassado, ou `None` se a tendencia atual (crescimento zero ou
  negativo) nunca alcancaria o limite.

## Problema resolvido

Esperar que um disco encha ou que uma tabela atinja seu limite de
linhas para so entao agir e tarde demais — e preciso saber com
antecedencia, em dias, quando isso vai acontecer no ritmo atual, para
que haja tempo de expandir a capacidade ou investigar um crescimento
anormal. Uma regressao linear simples sobre amostras historicas de uso
resolve isso de forma direta e facil de explicar em um alerta
operacional: "nesse ritmo, o disco enche em X dias" — deliberadamente
mais simples que um modelo estatistico sofisticado (que capturaria
sazonalidade ou crescimento exponencial), mas suficiente para o
planejamento de capacidade de curto prazo, onde a resposta precisa ser
clara e rapida de validar.

## Arquitetura

- `src/capacity_planner/forecaster.py` — `CapacityForecaster._fit_line`:
  calcula a inclinacao (slope) e o intercepto da reta de melhor ajuste
  pelo metodo classico dos minimos quadrados, a partir das somas
  `sum_x`, `sum_y`, `sum_xy`, `sum_xx` das amostras.

## Instalacao

```powershell
pip install -r requirements.txt
```

## Uso

```python
from capacity_planner.forecaster import CapacityForecaster
import time

forecaster = CapacityForecaster()
for timestamp, uso_em_gb in historico_de_uso_do_disco:
    forecaster.add_sample(timestamp, uso_em_gb)

dias_restantes = forecaster.days_until_threshold(limite=1000)  # limite de 1000 GB
if dias_restantes is not None and dias_restantes < 14:
    disparar_alerta_de_capacidade(dias_restantes)
```

## Testes

```powershell
pytest -v
```

11 testes cobrindo projecao exata sobre crescimento linear perfeito,
calculo da taxa de crescimento, dias ate o limite (incluindo quando ja
foi ultrapassado), retorno de `None` para uso estavel ou em declinio,
ajuste razoavel sobre amostras com ruido, dados insuficientes e todas
as amostras no mesmo timestamp.

## Limitacoes conhecidas

- Assume crescimento aproximadamente linear; nao captura sazonalidade
  (ex: picos semanais) nem crescimento exponencial, que exigiriam um
  modelo mais sofisticado (ARIMA, regressao com termos nao lineares).
- A projecao e tao confiavel quanto a estabilidade do padrao historico
  de crescimento; uma mudanca abrupta de comportamento (ex: uma nova
  feature que dobra a taxa de escrita) so e refletida apos amostras
  suficientes do novo padrao.

## Licenca

MIT
