import math
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

StatusPermitido = Literal["Aberto", "Em Andamento", "Resolvido"]
STATUS_PERMITIDOS = {"Aberto", "Em Andamento", "Resolvido"}
URGENCIAS_PERMITIDAS = {"Baixa", "Média", "Alta"}
PERFIS_CORPORATIVOS = ("corporativo", "admin_central", "operador_secretaria", "gestor_regional")


class RegistrarOcorrenciaSchema(BaseModel):
    model_config = ConfigDict(extra="ignore")

    tipo: str = Field(..., min_length=1, max_length=100)
    descricao: str = Field(..., min_length=1, max_length=1000)
    latitude: float
    longitude: float

    @field_validator("tipo", "descricao", mode="before")
    @classmethod
    def _strip_texto(cls, v):
        if v is None:
            return ""
        return str(v).strip()

    @field_validator("latitude", "longitude", mode="before")
    @classmethod
    def _rejeitar_booleano(cls, v):
        if isinstance(v, bool) or v is None:
            raise ValueError("Coordenada deve ser um número válido.")
        return v

    @field_validator("latitude")
    @classmethod
    def _validar_latitude(cls, v: float) -> float:
        if not math.isfinite(v) or not (-90.0 <= v <= 90.0):
            raise ValueError("Latitude fora do intervalo válido [-90, 90].")
        return v

    @field_validator("longitude")
    @classmethod
    def _validar_longitude(cls, v: float) -> float:
        if not math.isfinite(v) or not (-180.0 <= v <= 180.0):
            raise ValueError("Longitude fora do intervalo válido [-180, 180].")
        return v


class AtualizarStatusSchema(BaseModel):
    model_config = ConfigDict(extra="ignore")

    status: str = Field(..., min_length=1, max_length=30)
    observacao: str | None = Field(default=None, max_length=500)

    @field_validator("status", mode="before")
    @classmethod
    def _strip_status(cls, v):
        if v is None:
            return ""
        return str(v).strip()

    @field_validator("observacao", mode="before")
    @classmethod
    def _strip_observacao(cls, v):
        if v is None:
            return None
        limpo = str(v).strip()
        return limpo or None


class RevisarTriagemSchema(BaseModel):
    model_config = ConfigDict(extra="ignore")

    urgencia: Literal["Baixa", "Média", "Alta"]
    secretaria_sigla: str = Field(..., min_length=2, max_length=30)
    observacao: str | None = Field(default=None, max_length=500)

    @field_validator("secretaria_sigla", mode="before")
    @classmethod
    def _normalizar_sigla(cls, v):
        return str(v or "").strip().upper()
