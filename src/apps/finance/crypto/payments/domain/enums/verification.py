"""Outcomes of checking a NOWPayments payment."""

from enum import StrEnum


class VerifyStatus(StrEnum):
    UNAVAILABLE = "unavailable"
    NOT_FOUND = "not_found"
    INELIGIBLE = "ineligible"
    MISMATCH = "mismatch"
    OBSERVED = "observed"
    INCOMPLETE = "incomplete"
    CONFIRMED = "confirmed"
