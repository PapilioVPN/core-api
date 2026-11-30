"""Bind customer record operations and search to the request scope."""

from dishka import Provider, Scope, provide

from src.apps.shop.customers.profiles.app.interfaces.repositories import (
    ICustomerRepository,
)

from .app.interfaces.reads import IProfileSearch
from .app.interfaces.services import ICustomerService
from .app.services.crud import CustomerService
from .app.services.search import ProfileSearchService
from .infra.pg.repositories.crud import CustomerRepository


class ProfileProvider(Provider):
    scope = Scope.REQUEST

    repo = provide(CustomerRepository, provides=ICustomerRepository)
    service = provide(CustomerService, provides=ICustomerService)
    search = provide(ProfileSearchService, provides=IProfileSearch)
