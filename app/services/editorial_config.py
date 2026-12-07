"""Load and validate the project's central editorial configuration."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
CONFIG_PATH = ROOT / "config" / "editorial.json"
TEMPLATES_DIR = ROOT / "config" / "templates"

ALLOWED_TEMPLATES = {"presentation", "technical_sheet", "summary", "preface", "main_text"}


class EditorialConfigError(ValueError):
    """Raised when editorial.json is missing or invalid."""


def _require_number(data: dict[str, Any], key: str, context: str) -> float:
    value = data.get(key)
    if isinstance(value, bool) or not isinstance(value, (int, float)) or value < 0:
        raise EditorialConfigError(f"'{context}.{key}' deve ser um número não negativo.")
    return float(value)


def _require_color(data: dict[str, Any], key: str, context: str) -> str:
    value = data.get(key)
    if not isinstance(value, str) or len(value) != 7 or not value.startswith("#"):
        raise EditorialConfigError(f"'{context}.{key}' deve estar no formato #RRGGBB.")
    try:
        int(value[1:], 16)
    except ValueError as exc:
        raise EditorialConfigError(
            f"'{context}.{key}' deve estar no formato #RRGGBB."
        ) from exc
    return value


def load_editorial_config(path: Path | None = None) -> dict[str, Any]:
    """Read editorial.json and validate the values used by the PDF engine."""
    config_path = path or CONFIG_PATH
    try:
        config = json.loads(config_path.read_text(encoding="utf-8-sig"))
    except FileNotFoundError as exc:
        raise EditorialConfigError(
            f"Arquivo de configuração editorial não encontrado: {config_path}"
        ) from exc
    except json.JSONDecodeError as exc:
        raise EditorialConfigError(
            f"JSON editorial inválido na linha {exc.lineno}, coluna {exc.colno}."
        ) from exc

    if not isinstance(config, dict):
        raise EditorialConfigError("A configuração editorial deve ser um objeto JSON.")

    page = config.get("page")
    typography = config.get("typography")
    colors = config.get("colors")
    if not all(isinstance(section, dict) for section in (page, typography, colors)):
        raise EditorialConfigError(
            "A configuração precisa conter os objetos 'page', 'typography' e 'colors'."
        )

    for key in ("width_mm", "height_mm"):
        if _require_number(page, key, "page") <= 0:
            raise EditorialConfigError(f"'page.{key}' deve ser maior que zero.")

    margins = page.get("margins_mm")
    if not isinstance(margins, dict):
        raise EditorialConfigError("'page.margins_mm' deve ser um objeto.")
    for key in ("top", "bottom", "inner", "outer"):
        _require_number(margins, key, "page.margins_mm")

    for key in (
        "body_size_pt",
        "body_leading_pt",
        "footnote_size_pt",
        "chapter_size_pt",
        "running_header_size_pt",
        "title_size_pt",
        "author_size_pt",
        "small_size_pt",
        "paragraph_indent_mm",
        "paragraph_space_after_mm",
    ):
        _require_number(typography, key, "typography")

    if typography["body_leading_pt"] < typography["body_size_pt"]:
        raise EditorialConfigError(
            "'typography.body_leading_pt' não deve ser menor que o corpo do texto."
        )

    for key in ("ink", "accent", "secondary", "paper"):
        _require_color(colors, key, "colors")

    fonts = config.get("fonts", {})
    if not isinstance(fonts, dict):
        raise EditorialConfigError("'fonts' deve ser um objeto.")

    config.setdefault("edition_name", "Projeto Editorial")
    config["fonts"] = fonts
    return config



def load_template_config(name: str) -> dict[str, Any]:
    """Load one independent page-template configuration by its registered name."""
    if name not in ALLOWED_TEMPLATES:
        raise EditorialConfigError(f"Modelo editorial desconhecido: {name}")
    template_path = TEMPLATES_DIR / f"{name}.json"
    try:
        template = json.loads(template_path.read_text(encoding="utf-8-sig"))
    except FileNotFoundError as exc:
        raise EditorialConfigError(
            f"Configuração do modelo '{name}' não encontrada: {template_path}"
        ) from exc
    except json.JSONDecodeError as exc:
        raise EditorialConfigError(
            f"JSON inválido no modelo '{name}', linha {exc.lineno}, coluna {exc.colno}."
        ) from exc
    if not isinstance(template, dict) or template.get("model") != name:
        raise EditorialConfigError(
            f"A configuração do modelo '{name}' possui identificação inválida."
        )
    return template
