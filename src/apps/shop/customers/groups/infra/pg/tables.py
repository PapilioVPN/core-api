"""Storage for configured customer groups."""

from papilio.infra.db.table import BaseTable
from sqlalchemy import Index

from src.apps.shop.customers.groups.domain.models.db import CustomerGroupModel


class CustomerGroupTable(CustomerGroupModel, BaseTable, table=True):
    __table_args__ = (Index("ix_customer_groups_priority", "priority", "id"),)
