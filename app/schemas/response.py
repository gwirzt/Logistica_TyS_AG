"""
schemas/response.py
-------------------
Esquemas Pydantic genéricos para las respuestas de la API.
Proveen una estructura uniforme para éxito y error.
"""

from typing import Any, Optional

from pydantic import BaseModel


class SuccessResponse(BaseModel):
    """
    Respuesta genérica de éxito para operaciones POST.

    Attributes:
        success: Siempre True en respuestas exitosas.
        message: Mensaje descriptivo de la operación realizada.
        data:    Datos opcionales retornados por la operación.
    """

    success: bool = True
    message: str
    data: Optional[Any] = None


class ErrorResponse(BaseModel):
    """
    Respuesta genérica de error.

    Attributes:
        success: Siempre False en respuestas de error.
        message: Descripción del error ocurrido.
        detail:  Información adicional opcional sobre el error.
    """

    success: bool = False
    message: str
    detail: Optional[str] = None
