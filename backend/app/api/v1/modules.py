"""Disease module discovery routes."""

from fastapi import APIRouter, HTTPException

from app.modules.hair_follicle.aga import (
    DiseaseModuleDefinition,
    get_disease_module,
    list_disease_modules,
)

router = APIRouter(prefix="/api/v1/modules", tags=["modules"])


@router.get("", response_model=list[DiseaseModuleDefinition])
def modules_list():
    return list_disease_modules()


@router.get("/{module_id}", response_model=DiseaseModuleDefinition)
def module_get(module_id: str):
    mod = get_disease_module(module_id)
    if mod is None:
        raise HTTPException(status_code=404, detail="Disease module not found")
    return mod
