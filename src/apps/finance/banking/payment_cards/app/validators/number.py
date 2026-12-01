"""Verify the checksum of a destination card number."""

from pydantic_core import PydanticCustomError


class CardNumberValidator:
    @staticmethod
    def check(value: str) -> str:
        """Check the Luhn digit of a number already parsed as 16 digits."""
        if len(set(value)) == 1:
            raise PydanticCustomError(
                "invalid_card_number",
                "Card number cannot contain one repeated digit",
            )
        checksum = 0
        for index, character in enumerate(value):
            digit = int(character)
            if index % 2 == 0:
                digit *= 2
                if digit > 9:
                    digit -= 9
            checksum += digit
        if checksum % 10 != 0:
            raise PydanticCustomError(
                "invalid_card_number_checksum",
                "Card number checksum is invalid",
            )
        return value
