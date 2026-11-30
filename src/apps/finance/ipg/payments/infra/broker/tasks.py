"""Declare the typed IPG reconciliation task."""

from papilio_tasks.apps.schedulers import Task

from src.apps.finance.ipg.payments.domain.models.verify import VerifyBatch

from ...domain.dtos.verify import VerifyPolicy, VerifyWork
from ...routers.schemas.records import PaymentOutput
from .config import BrokerConfig

type VerifyJobs = tuple[tuple[str, VerifyWork], ...]

verify_payments = Task[[VerifyPolicy], VerifyJobs](
    name=BrokerConfig.verify_task
)
check_payments = Task[[VerifyWork], VerifyBatch[PaymentOutput]](
    name=BrokerConfig.check_task
)
