"""Validate complete and partial settings submitted by the Finance panel."""

from papilio.schemas.inputs import BaseDTO
from pydantic import StrictBool
from pydantic_core import MISSING

from .types import Digits, WindowMinutes


class TransferSettingsWrite(BaseDTO):
    auto_confirm: StrictBool
    digits: Digits
    window_minutes: WindowMinutes | None


class TransferSettingsUpdate(BaseDTO):
    auto_confirm: StrictBool | MISSING = MISSING
    digits: Digits | MISSING = MISSING
    window_minutes: WindowMinutes | None | MISSING = MISSING
