from pathlib import Path
from rest_framework.exceptions import ValidationError

ALLOWED_DOC_EXTENSIONS = {'.pdf', '.png', '.jpg', '.jpeg', '.webp'}
ALLOWED_IMAGE_EXTENSIONS = {'.png', '.jpg', '.jpeg', '.webp'}
MAX_UPLOAD_BYTES = 5 * 1024 * 1024  # 5 MB

MAGIC_SIGNATURES = {
    '.pdf': (b'%PDF-',),
    '.png': (b'\x89PNG\r\n\x1a\n',),
    '.jpg': (b'\xff\xd8\xff',),
    '.jpeg': (b'\xff\xd8\xff',),
    '.webp': (b'RIFF',),
}


def sanitize_csv_cell(value: object) -> str:
    """Previene CSV Formula Injection en exportaciones."""
    text = '' if value is None else str(value)
    if text and text[0] in ('=', '+', '-', '@', '\t', '\r'):
        return "'" + text
    return text


def validate_uploaded_file(uploaded_file, *, images_only: bool = False, max_bytes: int = MAX_UPLOAD_BYTES):
    """
    Valida extensión, tamaño, tipo MIME declarado y firma mágica (magic bytes) del contenido.
    """
    if not uploaded_file:
        return uploaded_file

    ext = Path(uploaded_file.name).suffix.lower()
    allowed_exts = ALLOWED_IMAGE_EXTENSIONS if images_only else ALLOWED_DOC_EXTENSIONS
    if ext not in allowed_exts:
        raise ValidationError(f'Extensión de archivo no permitida ({ext}).')

    if uploaded_file.size > max_bytes:
        raise ValidationError(f'El archivo excede el tamaño máximo permitido ({max_bytes // (1024 * 1024)} MB).')

    content_type = (getattr(uploaded_file, 'content_type', '') or '').lower()
    if images_only and content_type and not content_type.startswith('image/'):
        raise ValidationError('El tipo MIME del archivo no corresponde a una imagen válida.')

    pos = uploaded_file.tell() if hasattr(uploaded_file, 'tell') else 0
    header = uploaded_file.read(16)
    if hasattr(uploaded_file, 'seek'):
        uploaded_file.seek(pos)

    expected_sigs = MAGIC_SIGNATURES.get(ext, ())
    if expected_sigs and not any(header.startswith(sig) for sig in expected_sigs):
        raise ValidationError('El contenido del archivo no coincide con su extensión declarada.')

    return uploaded_file
