from pathlib import Path
import zipfile
import pyzipper
from PIL import Image
from pypdf import PdfReader, PdfWriter
import pikepdf

def safe_name(name: str) -> str:
    # Strip path components supplied by uploaded filenames.
    return Path(name or "file").name.replace("\x00", "")[:180] or "file"

def make_zip(source: Path, output: Path, password: str | None = None):
    compression = zipfile.ZIP_DEFLATED
    if password:
        with pyzipper.AESZipFile(output, "w", compression=compression,
                                 encryption=pyzipper.WZ_AES) as zf:
            zf.setpassword(password.encode("utf-8"))
            zf.setencryption(pyzipper.WZ_AES, nbits=256)
            zf.write(source, arcname=safe_name(source.name))
    else:
        with zipfile.ZipFile(output, "w", compression=compression, compresslevel=7) as zf:
            zf.write(source, arcname=safe_name(source.name))

def compress_image(source: Path, output: Path, quality: int = 78):
    with Image.open(source) as img:
        if img.mode not in ("RGB", "L"):
            img = img.convert("RGB")
        img.save(output, format="JPEG", quality=quality, optimize=True)

def resize_image(source: Path, output: Path, max_side: int = 1600):
    with Image.open(source) as img:
        img.thumbnail((max_side, max_side))
        if img.mode not in ("RGB", "L"):
            img = img.convert("RGB")
        img.save(output, format="JPEG", quality=88, optimize=True)

def merge_pdfs(sources: list[Path], output: Path):
    writer = PdfWriter()
    for source in sources:
        reader = PdfReader(str(source))
        for page in reader.pages:
            writer.add_page(page)
    with output.open("wb") as f:
        writer.write(f)

def compress_pdf(source: Path, output: Path):
    with pikepdf.open(source) as pdf:
        pdf.save(output, compress_streams=True, object_stream_mode=pikepdf.ObjectStreamMode.generate)
