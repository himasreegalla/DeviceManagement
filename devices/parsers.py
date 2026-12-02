import json
from decimal import Decimal

from rest_framework.parsers import JSONParser
from rest_framework.exceptions import ParseError


def reject_non_finite(value):
    raise ValueError(
        f"Non-finite JSON number is not permitted: {value}"
    )


def reject_duplicate_keys(pairs):
    result = {}

    for key, value in pairs:
        if key in result:
            raise ValueError(
                f"Duplicate JSON key: {key}"
            )

        result[key] = value

    return result


class StrictJSONParser(JSONParser):

    def parse(
        self,
        stream,
        media_type=None,
        parser_context=None
    ):
        try:
            return json.load(
                stream,
                parse_float=Decimal,
                parse_constant=reject_non_finite,
                object_pairs_hook=reject_duplicate_keys,
            )

        except (ValueError, UnicodeError, ArithmeticError):
            raise ParseError(
                "Malformed JSON or invalid JSON value."
            )