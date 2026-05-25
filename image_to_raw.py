import struct
import os
import tempfile
from pathlib import Path
from PIL import Image

TYPE_BW = 0
TYPE_GRAY = 1
TYPE_COLOR = 2

TYPE_NAMES = {TYPE_BW: "ч/б", TYPE_GRAY: "grayscale", TYPE_COLOR: "цветное"}
HEADER_SIZE = 12  # "RAW" (3) + тип (1) + ширина (4) + высота (4)


def _detect_type(name: str, img: Image.Image):
    """Определяет тип изображения по имени файла, затем по содержимому."""
    name = name.lower()
    if "алг1" in name:
        return TYPE_COLOR
    if "алг2" in name:
        return TYPE_GRAY
    if "алг3" in name:
        return TYPE_BW
    # автоопределение по числу каналов
    mode = img.mode
    if mode in ("1",):
        return TYPE_BW
    if mode in ("L", "P"):
        return TYPE_GRAY
    return TYPE_COLOR


def image_to_raw(input_path: str, output_path: str) -> dict:
    """
    Конвертирует изображение в собственный RAW-формат.

    Формат файла:
      Байты 0-2  : сигнатура "RAW"
      Байт  3    : тип (0=ч/б, 1=grayscale, 2=цветное)
      Байты 4-7  : ширина пикселей (big-endian uint32)
      Байты 8-11 : высота пикселей (big-endian uint32)
      Байты 12+  : данные пикселей:
                     цветное   — 3 байта на пиксель (R, G, B)
                     grayscale — 1 байт на пиксель (яркость 0-255)
                     ч/б       — 1 байт на пиксель (0x00 = чёрный, 0xFF = белый)
    """
    img = Image.open(input_path)
    width, height = img.size
    img_type = _detect_type(Path(input_path).stem, img)

    if img_type == TYPE_COLOR:
        img = img.convert("RGB")
        pixels = bytes(img.tobytes())          # 3 байта на пиксель
        bytes_per_pixel = 3
    elif img_type == TYPE_GRAY:
        img = img.convert("L")
        pixels = bytes(img.tobytes())          # 1 байт на пиксель
        bytes_per_pixel = 1
    else:  # TYPE_BW
        img = img.convert("L")
        pixels = bytes(0xFF if p >= 128 else 0x00 for p in img.tobytes())  # 1 байт
        bytes_per_pixel = 1

    header = b"RAW"
    header += struct.pack(">B", img_type)
    header += struct.pack(">II", width, height)

    with open(output_path, "wb") as f:
        f.write(header + pixels)

    raw_size = HEADER_SIZE + len(pixels)
    orig_size = Path(input_path).stat().st_size

    # Сохраняем временный PNG для сравнения
    with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tmp:
        tmp_png = tmp.name
    try:
        img.save(tmp_png, format="PNG")
        png_size = Path(tmp_png).stat().st_size
    finally:
        os.unlink(tmp_png)

    # Сохраняем временный JPEG для сравнения (quality=85 — стандарт)
    with tempfile.NamedTemporaryFile(suffix=".jpg", delete=False) as tmp:
        tmp_jpg = tmp.name
    try:
        img_rgb = img.convert("RGB") if img.mode not in ("RGB",) else img
        img_rgb.save(tmp_jpg, format="JPEG", quality=85)
        ref_jpg_size = Path(tmp_jpg).stat().st_size
    finally:
        os.unlink(tmp_jpg)

    # Коэффициент сжатия = raw_size / compressed_size
    # (во сколько раз несжатый raw больше сжатого формата)
    return {
        "файл": Path(input_path).name,
        "тип": TYPE_NAMES[img_type],
        "разрешение": f"{width}x{height}",
        "байт_на_пиксель": bytes_per_pixel,
        "размер_оригинала": orig_size,
        "размер_raw": raw_size,
        "размер_png": png_size,
        "размер_jpg85": ref_jpg_size,
        # сколько раз RAW больше — это и есть коэффициент сжатия формата
        "коэф_сжатия_оригинала": round(raw_size / orig_size, 2),
        "коэф_сжатия_png": round(raw_size / png_size, 2),
        "коэф_сжатия_jpg85": round(raw_size / ref_jpg_size, 2),
    }


def raw_to_image(input_path: str, output_path: str):
    """Восстанавливает изображение из собственного RAW-формата."""
    with open(input_path, "rb") as f:
        data = f.read()

    assert data[:3] == b"RAW", "Не наш raw-формат!"
    img_type = data[3]
    width, height = struct.unpack(">II", data[4:12])
    pixels = data[12:]

    if img_type == TYPE_BW:
        img = Image.frombytes("L", (width, height), pixels)
        img = img.point(lambda p: 255 if p >= 128 else 0)
    elif img_type == TYPE_GRAY:
        img = Image.frombytes("L", (width, height), pixels)
    else:
        img = Image.frombytes("RGB", (width, height), pixels)

    img.save(output_path)
    print(f"Восстановлено: {output_path}")


def _human(n: int) -> str:
    for unit in ("Б", "КБ", "МБ", "ГБ"):
        if n < 1024:
            return f"{n:.0f} {unit}"
        n /= 1024
    return f"{n:.1f} ГБ"


def main():
    images_dir = Path("images")
    raw_dir = Path("raw")
    raw_dir.mkdir(exist_ok=True)

    extensions = [".jpg", ".jpeg", ".png", ".bmp", ".webp"]
    seen: set = set()
    found = []
    for ext in extensions:
        for p in list(images_dir.glob(f"*{ext}")) + list(images_dir.glob(f"*{ext.upper()}")):
            if p.name.lower() not in seen:
                seen.add(p.name.lower())
                found.append(p)

    if not found:
        print("Изображения не найдены в папке images/")
        return

    results = []
    for img_path in sorted(found):
        raw_path = raw_dir / (img_path.stem + ".raw")
        try:
            info = image_to_raw(str(img_path), str(raw_path))
            results.append(info)
        except Exception as e:
            print(f"Ошибка при обработке {img_path.name}: {e}")

    if not results:
        return

    # Заголовок таблицы
    col = [24, 10, 14, 12, 12, 12, 10, 10, 10]
    header = (
        f"{'Файл':<{col[0]}} {'Тип':<{col[1]}} {'Разрешение':<{col[2]}}"
        f" {'RAW':<{col[3]}} {'Ориг':<{col[4]}} {'PNG':<{col[5]}}"
        f" {'×Ориг':<{col[6]}} {'×PNG':<{col[7]}} {'×JPG85':<{col[8]}}"
    )
    print(header)
    print("-" * sum(col))

    for r in results:
        print(
            f"{r['файл']:<{col[0]}} {r['тип']:<{col[1]}} {r['разрешение']:<{col[2]}}"
            f" {_human(r['размер_raw']):<{col[3]}} {_human(r['размер_оригинала']):<{col[4]}}"
            f" {_human(r['размер_png']):<{col[5]}}"
            f" {r['коэф_сжатия_оригинала']:.2f}x  {r['коэф_сжатия_png']:.2f}x"
            f"  {r['коэф_сжатия_jpg85']:.2f}x"
        )

    print()
    print("Легенда столбцов:")
    print("  RAW    — размер нашего raw-файла (несжатые пиксели + 12-байтовый заголовок)")
    print("  Ориг   — размер исходного файла (JPG/PNG из папки images/)")
    print("  PNG    — размер при пересохранении в PNG (без потерь)")
    print("  ×Ориг  — во сколько раз RAW > оригинала = коэффициент сжатия оригинального формата")
    print("  ×PNG   — во сколько раз RAW > PNG (оценка сжатия PNG без потерь)")
    print("  ×JPG85 — во сколько раз RAW > JPEG(q=85) (оценка сжатия JPEG)")
    print()
    print("Вывод:")
    print("  Значения ×Ориг / ×PNG / ×JPG85 показывают, во сколько раз стандартный")
    print("  формат компактнее «голых» пиксельных данных без сжатия.")
    print()
    print("RAW файлы сохранены в папку raw/")


if __name__ == "__main__":
    os.chdir(Path(__file__).parent)
    main()
