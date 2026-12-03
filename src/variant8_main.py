"""РљРѕРЅРІРµСЂС‚РµСЂ СѓС‡РµР±РЅРѕРіРѕ СЏР·С‹РєР° РєРѕРЅС„РёРіСѓСЂР°С†РёРё.

Р’Р°СЂРёР°РЅС‚ 8: РїСЂРµРѕР±СЂР°Р·РѕРІР°РЅРёРµ РІ JSON.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path
from typing import Any

from lark import Lark, Transformer, UnexpectedInput
from lark.exceptions import VisitError


GRAMMAR_PATH = Path(__file__).with_name("variant8_grammar.lark")


class BuildValues(Transformer):
    """РџСЂРµРѕР±СЂР°Р·СѓРµС‚ РґРµСЂРµРІРѕ СЂР°Р·Р±РѕСЂР°."""

    def number(self, items: list[Any]) -> int | float:
        token = str(items[0])
        if "." in token or "e" in token.lower():
            value = float(token)
            if not math.isfinite(value):
                raise ValueError(
                    f"Р§РёСЃР»Рѕ {token!r} РІС‹С…РѕРґРёС‚ Р·Р° РїСЂРµРґРµР»С‹ "
                    "РґРѕРїСѓСЃС‚РёРјРѕРіРѕ РґРёР°РїР°Р·РѕРЅР°"
                )
            return value
        return int(token)

    def string(self, items: list[Any]) -> str:
        return json.loads(str(items[0]))

    def reference(self, items: list[Any]) -> tuple[str, str]:
        token = str(items[0])
        return ("reference", token[2:-1])

    def array(self, items: list[Any]) -> list[Any]:
        return list(items)

    def declaration(self, items: list[Any]) -> tuple[str, Any]:
        return str(items[0]), items[1]

    def start(self, items: list[Any]) -> list[tuple[str, Any]]:
        return list(items)


class ConfigurationError(Exception):
    """РћС€РёР±РєР° СЃРµРјР°РЅС‚РёРєРё РєРѕРЅС„РёРіСѓСЂР°С†РёРё."""


def create_parser() -> Lark:
    """РЎРѕР·РґР°С‘С‚ LALR-РїР°СЂСЃРµСЂ РїРѕ С„Р°Р№Р»Сѓ grammar.lark."""
    return Lark.open(
        str(GRAMMAR_PATH),
        parser="lalr",
        start="start",
        maybe_placeholders=False,
    )


def evaluate_value(
    value: Any,
    expressions: dict[str, Any],
    resolved: dict[str, Any],
    resolving: set[str],
) -> Any:
    """Р’С‹С‡РёСЃР»СЏРµС‚ Р·РЅР°С‡РµРЅРёРµ, РјР°СЃСЃРёРІ РёР»Рё СЃСЃС‹Р»РєСѓ."""
    if isinstance(value, tuple) and value[0] == "reference":
        return evaluate_name(value[1], expressions, resolved, resolving)
    if isinstance(value, list):
        return [
            evaluate_value(item, expressions, resolved, resolving)
            for item in value
        ]
    return value


def evaluate_name(
    name: str,
    expressions: dict[str, Any],
    resolved: dict[str, Any],
    resolving: set[str],
) -> Any:
    """Р’С‹С‡РёСЃР»СЏРµС‚ РєРѕРЅСЃС‚Р°РЅС‚Сѓ."""
    if name in resolved:
        return resolved[name]
    if name not in expressions:
        raise ConfigurationError(
            f"РЅРµРѕР±СЉСЏРІР»РµРЅРЅР°СЏ РєРѕРЅСЃС‚Р°РЅС‚Р°: {name!r}"
        )
    if name in resolving:
        raise ConfigurationError(
            "Р¦РёРєР»РёС‡РµСЃРєР°СЏ СЃСЃС‹Р»РєР° РЅР° РєРѕРЅСЃС‚Р°РЅС‚Сѓ: "
            f"{name!r}"
        )
    resolving.add(name)
    try:
        result = evaluate_value(
            expressions[name], expressions, resolved, resolving
        )
        resolved[name] = result
        return result
    finally:
        resolving.remove(name)


def resolve_constants(declarations: list[tuple[str, Any]]) -> dict[str, Any]:
    """РџСЂРѕРІРµСЂСЏРµС‚ РѕР±СЉСЏРІР»РµРЅРёСЏ."""
    expressions: dict[str, Any] = {}
    for name, expression in declarations:
        if name in expressions:
            raise ConfigurationError(
                "РљРѕРЅСЃС‚Р°РЅС‚Р° РѕР±СЉСЏРІР»РµРЅР° РїРѕРІС‚РѕСЂРЅРѕ: "
                f"{name!r}"
            )
        expressions[name] = expression

    resolved: dict[str, Any] = {}
    resolving: set[str] = set()
    for name in expressions:
        evaluate_name(name, expressions, resolved, resolving)
    return resolved


def convert_text(source: str) -> dict[str, Any]:
    """Р Р°Р·Р±РёСЂР°РµС‚ РёСЃС…РѕРґРЅС‹Р№ С‚РµРєСЃС‚.

    Р’РѕР·РІСЂР°С‰Р°РµС‚ СЃР»РѕРІР°СЂСЊ РІС‹С‡РёСЃР»РµРЅРЅС‹С… РєРѕРЅСЃС‚Р°РЅС‚.
    """
    parser = create_parser()
    try:
        tree = parser.parse(source)
        declarations = BuildValues().transform(tree)
    except UnexpectedInput as error:
        context = error.get_context(source, span=40).strip()
        raise ConfigurationError(
            "РЎРёРЅС‚Р°РєСЃРёС‡РµСЃРєР°СЏ РѕС€РёР±РєР°: "
            f"СЃС‚СЂРѕРєР° {error.line}, "
            f"СЃС‚РѕР»Р±РµС† {error.column}\n{context}"
        ) from error
    except VisitError as error:
        if isinstance(error.orig_exc, ValueError):
            raise ConfigurationError(str(error.orig_exc)) from error
        raise
    return resolve_constants(declarations)


def main() -> int:
    """Р§РёС‚Р°РµС‚ РІС…РѕРґРЅРѕР№ С„Р°Р№Р» Рё Р·Р°РїРёСЃС‹РІР°РµС‚ JSON."""
    argument_parser = argparse.ArgumentParser(
        description=(
            "РџСЂРµРѕР±СЂР°Р·РѕРІР°РЅРёРµ СѓС‡РµР±РЅРѕРіРѕ "
            "РєРѕРЅС„РёРіСѓСЂР°С†РёРѕРЅРЅРѕРіРѕ СЏР·С‹РєР° РІ JSON"
        )
    )
    argument_parser.add_argument(
        "input", help="РїСѓС‚СЊ Рє РІС…РѕРґРЅРѕРјСѓ С„Р°Р№Р»Сѓ"
    )
    argument_parser.add_argument(
        "output", help="РїСѓС‚СЊ Рє РІС‹С…РѕРґРЅРѕРјСѓ JSON-С„Р°Р№Р»Сѓ"
    )
    args = argument_parser.parse_args()

    try:
        source = Path(args.input).read_text(encoding="utf-8")
        result = convert_text(source)
        output = json.dumps(
            result, ensure_ascii=False, indent=2, allow_nan=False
        )
        Path(args.output).write_text(output + "\n", encoding="utf-8")
    except (OSError, ConfigurationError, ValueError) as error:
        print(f"РћС€РёР±РєР°: {error}", file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())

