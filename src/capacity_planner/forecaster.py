from typing import List, Optional, Tuple

SECONDS_PER_DAY = 86400.0


class InsufficientDataError(Exception):
    pass


class CapacityForecaster:
    """Projeta quando um recurso (ex: uso de disco, numero de linhas em
    uma tabela, contagem de conexoes) vai atingir um limite de
    capacidade, ajustando uma regressao linear simples (minimos
    quadrados) sobre o historico de amostras -- a tecnica basica por
    tras de alertas de planejamento de capacidade como "o disco X vai
    encher em aproximadamente 12 dias no ritmo atual de crescimento".

    A projecao assume crescimento aproximadamente linear no curto prazo
    (razoavel para a maioria dos recursos operacionais em uma janela de
    poucas semanas) e e deliberadamente simples: ela NAO tenta capturar
    sazonalidade ou crescimento exponencial, privilegiando uma resposta
    clara e facil de explicar ("nesse ritmo, o disco enche em X dias")
    sobre um modelo estatistico mais sofisticado e dificil de validar
    rapidamente em um alerta operacional.
    """

    def __init__(self):
        self._samples: List[Tuple[float, float]] = []

    def add_sample(self, timestamp: float, usage: float) -> None:
        self._samples.append((timestamp, usage))

    def sample_count(self) -> int:
        return len(self._samples)

    def _fit_line(self) -> Tuple[float, float]:
        """Ajusta uma reta usage = slope * timestamp + intercept pelo
        metodo dos minimos quadrados. Retorna (slope, intercept), onde
        slope esta em unidades de uso por segundo."""
        if len(self._samples) < 2:
            raise InsufficientDataError("sao necessarias pelo menos 2 amostras para projetar uma tendencia")

        n = len(self._samples)
        sum_x = sum(t for t, _ in self._samples)
        sum_y = sum(u for _, u in self._samples)
        sum_xy = sum(t * u for t, u in self._samples)
        sum_xx = sum(t * t for t, _ in self._samples)

        denominator = n * sum_xx - sum_x * sum_x
        if denominator == 0:
            # todas as amostras tem o mesmo timestamp: nao ha variacao no tempo
            # para estimar uma taxa de crescimento
            raise InsufficientDataError("todas as amostras tem o mesmo timestamp; nao ha tendencia temporal a ajustar")

        slope = (n * sum_xy - sum_x * sum_y) / denominator
        intercept = (sum_y - slope * sum_x) / n
        return slope, intercept

    def growth_rate_per_day(self) -> float:
        slope, _ = self._fit_line()
        return slope * SECONDS_PER_DAY

    def forecast_usage_at(self, timestamp: float) -> float:
        slope, intercept = self._fit_line()
        return slope * timestamp + intercept

    def days_until_threshold(self, threshold: float, from_timestamp: Optional[float] = None) -> Optional[float]:
        """Retorna quantos dias faltam, a partir de `from_timestamp` (o
        timestamp da amostra mais recente, por padrao), ate que o uso
        projetado alcance `threshold`. Retorna None se a tendencia atual
        de crescimento nunca alcancaria o limite (crescimento zero ou
        negativo)."""
        slope, intercept = self._fit_line()
        if from_timestamp is None:
            from_timestamp = max(t for t, _ in self._samples)

        if slope <= 0:
            return None

        current_projected_usage = slope * from_timestamp + intercept
        if current_projected_usage >= threshold:
            return 0.0

        seconds_until_threshold = (threshold - current_projected_usage) / slope
        return seconds_until_threshold / SECONDS_PER_DAY
