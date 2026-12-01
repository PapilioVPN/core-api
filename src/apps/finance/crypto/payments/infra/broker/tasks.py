"""Declare the typed Plisio reconciliation tasks."""

from papilio_tasks.apps.schedulers import Task

from ...domain.dtos.verify import VerifyPolicy, VerifyWork
from ...domain.models.verify import VerifyBatch
from .config import BrokerConfig

type VerifyJobs = tuple[tuple[str, VerifyWork], ...]

verify_payments = Task[[VerifyPolicy], VerifyJobs](
    name=BrokerConfig.verify_task
)
check_payments = Task[[VerifyWork], VerifyBatch](name=BrokerConfig.check_task)
