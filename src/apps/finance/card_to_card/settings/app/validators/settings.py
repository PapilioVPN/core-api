"""Validate the matching policy for automatic transfer confirmation."""

from papilio.errors.exceptions import ValidationException


class SettingsValidator:
    @staticmethod
    def window(auto_confirm: bool, window_minutes: int | None) -> None:
        """Require a window when automatic confirmation is on."""
        if auto_confirm and window_minutes is None:
            raise ValidationException(
                message="Auto confirmation requires a matching window.",
                message_code="card_transfer_window_required",
                loc=["window_minutes"],
            )
