import io
from pathlib import Path
import uuid

from PIL import Image, UnidentifiedImageError

FORMATOS_PERMITIDOS = {"JPEG": ".jpg", "PNG": ".png", "WEBP": ".webp"}
MAX_UPLOAD_BYTES = 5 * 1024 * 1024  # 5 MB


def validar_e_salvar_foto(conteudo_bytes: bytes, diretorio_destino: Path) -> str:
    """Valida assinatura binária, limita tamanho, remove metadados EXIF e salva arquivo seguro."""
    if not conteudo_bytes:
        raise ValueError("Arquivo de imagem vazio.")
    if len(conteudo_bytes) > MAX_UPLOAD_BYTES:
        raise ValueError("A imagem excede o limite máximo de 5 MB.")

    try:
        with Image.open(io.BytesIO(conteudo_bytes)) as img_verificacao:
            formato = (img_verificacao.format or "").upper()
            img_verificacao.verify()
    except (UnidentifiedImageError, OSError) as exc:
        raise ValueError("Arquivo enviado não é uma imagem válida (JPEG, PNG ou WebP).") from exc

    if formato not in FORMATOS_PERMITIDOS:
        raise ValueError("Formato de imagem não suportado. Envie JPEG, PNG ou WebP.")

    # Reabre e regrava apenas os pixels limpos para remover EXIF/GPS/metadados da câmera
    with Image.open(io.BytesIO(conteudo_bytes)) as img:
        modo = "RGBA" if formato in ("PNG", "WEBP") and img.mode in ("RGBA", "LA") else "RGB"
        img_limpa = img.convert(modo)
        img_limpa.thumbnail((1920, 1920))

        diretorio_destino.mkdir(parents=True, exist_ok=True)
        nome_arquivo = f"{uuid.uuid4().hex}{FORMATOS_PERMITIDOS[formato]}"
        caminho_final = diretorio_destino / nome_arquivo

        save_kwargs = {"optimize": True}
        if formato == "JPEG":
            save_kwargs["quality"] = 85
        img_limpa.save(caminho_final, format=formato, **save_kwargs)

    return nome_arquivo
