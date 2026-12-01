"""Select a bounded chart period."""

from papilio.schemas.inputs import BaseDTO

from ..enums.period import Period


class ChartQuery(BaseDTO):
    type: Period = Period.DAY
