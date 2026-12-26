"""Ebook PDF download endpoints for aiDeven."""

from __future__ import annotations

from pathlib import Path
from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
router = APIRouter(prefix="/api/downloads", tags=["downloads"])

_EBOOK_FILES: dict[str, tuple[str, str, str | None]] = {
    "human-operating-manual": (
        "output/products/ebooks/human_operating_manual/The_Full_Human_Operating_Manual.pdf",
        "The_Full_Human_Operating_Manual_Complete_Master_Edition.pdf",
        "ebooks/The Full Human Operating Manual.pdf",
    ),
    "nine-swallow-guide": (
        "output/products/ebooks/nine_swallow_guide/The_9-Swallow_Nutrition_Guide.pdf",
        "The_9-Swallow_Nutrition_Guide_25Page_Illustrated_Ebook.pdf",
        None,
    ),
    "swallow-recipe-vault": (
        "output/products/ebooks/swallow_recipe_vault/The_30_Recipe_2Minute_Swallow_Vault.pdf",
        "The_30_Recipe_2Minute_Swallow_Vault_11Page_PDF.pdf",
        None,
    ),
    "baking-cup-cheat-sheet": (
        "output/products/ebooks/baking_cup_cheat_sheet/Free_Baking_Cup_Calorie_Cheat_Sheet.pdf",
        "Free_Cake_Baking_Cup_Calorie_Cheat_Sheet.pdf",
        None,
    ),
}


def _serve_ebook(slug: str) -> FileResponse:
    rel_primary, download_name, rel_fallback = _EBOOK_FILES[slug]
    pdf_path = ROOT_DIR / rel_primary
    if not pdf_path.exists() and rel_fallback:
        pdf_path = ROOT_DIR / rel_fallback
    if not pdf_path.exists():
        raise HTTPException(status_code=404, detail=f"{download_name} not found")
    return FileResponse(path=str(pdf_path), media_type="application/pdf", filename=download_name)


@router.get("/human-operating-manual")
def download_human_operating_manual() -> FileResponse:
    return _serve_ebook("human-operating-manual")


@router.get("/nine-swallow-guide")
def download_nine_swallow_guide() -> FileResponse:
    return _serve_ebook("nine-swallow-guide")


@router.get("/swallow-recipe-vault")
def download_swallow_recipe_vault() -> FileResponse:
    return _serve_ebook("swallow-recipe-vault")


@router.get("/baking-cup-cheat-sheet")
def download_baking_cup_cheat_sheet() -> FileResponse:
    return _serve_ebook("baking-cup-cheat-sheet")
