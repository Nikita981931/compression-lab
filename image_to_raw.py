import struct
import os
from pathlib import Path
from PIL import Image

TYPE_BW = 0
TYPE_GRAY = 1
TYPE_COLOR = 2

TYPE_NAMES = {TYPE_BW: "ч/б", TYPE_GRAY: "grayscale", TYPE_COLOR: "цветное"}
HEADER_SIZE = 12  # "RAW" (3) + тип (1) + ширина (4) + высота (4)


def image_to_raw(input_path: str, output_path: str) -> dict:
    img = Image.open(input_path)
    width, height = img.size

    # Определяем тип по имени файла (алг1=цвет, алг2=gray, алг3=ч/б)
    name = Path(input_path).stem.lower()
    if "алг1" in name:
        img = img.convert("RGB")
        img_type = TYPE_COLOR
        pixels = bytes(img.tobytes())  # 3 байта на пиксель
    elif "алг2" in name:
        img = img.convert("L")
        img_type = TYPE_GRAY
        pixels = bytes(img.tobytes())  # 1 байт на пиксель
    elif "алг3" in name:
        # Пороговое преобразование → чистое ч/б
        img = img.convert("L")
        img_type = TYPE_BW
        pixels = bytes(0xFF if p >= 128 else 0x00 for p in img.tobytes())
    else:
        # Автоопределение
        img = img.convert("RGB")
        img_type = TYPE_COLOR
        pixels = bytes(img.tobytes())

    header = b"RAW"
    header += struct.pack(">B", img_type)
    header += struct.pack(">II", width, height)

    with open(output_path, "wb") as f:
        f.write(header + pixels)

    raw_size = HEADER_SIZE + len(pixels)
    orig_size = Path(input_path).stat().st_size

    return {
        "файл": Path(input_path).name,
        "тип": TYPE_NAMES[img_type],
        "разрешение": f"{width}x{height}",
        "байт на пиксель": 3 if img_type == TYPE_COLOR else 1,
        "размер оригинала": orig_size,
        "размер raw": raw_size,
        "raw / оригинал (во сколько раз raw больше)": round(raw_size / orig_size, 2),
        "оригинал / raw (коэф. сжатия оригинала)": round(raw_size / orig_size, 2),
    }


def raw_to_image(input_path: str, output_path: str):
    with open(input_path, "rb") as f:
        data = f.read()

    assert data[:3] == b"RAW", "Не наш raw-формат!"
    img_type = data[3]
    width, height = struct.unpack(">II", data[4:12])
    pixels = data[12:]

    if img_type == TYPE_BW:
        img = Image.frombytes("L", (width, height), pixels)
        img = img.point(lambda p: 255 if p >= 128 else 0, "1")
    elif img_type == TYPE_GRAY:
        img = Image.frombytes("L", (width, height), pixels)
    else:
        img = Image.frombytes("RGB", (width, height), pixels)

    img.save(output_path)
    print(f"Восстановлено: {output_path}")


def main():
    images_dir = Path("images")
    raw_dir = Path("raw")

    # Ищем все изображения в папке images
    extensions = [".jpg", ".jpeg", ".png", ".bmp", ".webp"]
    seen = set()
    found = []
    for ext in extensions:
        for p in list(images_dir.glob(f"*{ext}")) + list(images_dir.glob(f"*{ext.upper()}")):
            if p.name.lower() not in seen:
                seen.add(p.name.lower())
                found.append(p)

    if not found:
        print("Изображения не найдены в папке images/")
        print("Положи файлы лаба1алг1.jpg, лаба1алг2.jpg, лаба1алг3.jpg в папку images/")
        return

    print(f"{'Файл':<20} {'Тип':<12} {'Разрешение':<12} {'Б/пкс':<7} {'Ориг (байт)':<14} {'RAW (байт)':<14} {'RAW/Ориг'}")
    print("-" * 100)

    for img_path in sorted(found):
        raw_path = raw_dir / (img_path.stem + ".raw")
        try:
            info = image_to_raw(str(img_path), str(raw_path))
            ratio = info["raw / оригинал (во сколько раз raw больше)"]
            print(
                f"{info['файл']:<20} {info['тип']:<12} {info['разрешение']:<12} "
                f"{info['байт на пиксель']:<7} {info['размер оригинала']:<14} "
                f"{info['размер raw']:<14} {ratio:.2f}x"
            )
        except Exception as e:
            print(f"Ошибка при обработке {img_path.name}: {e}")

    print()
    print("Интерпретация:")
    print("  RAW/Ориг > 1 -> оригинал сжат (JPG/PNG эффективно сжали данные)")
    print("  RAW/Ориг -- это и есть приблизительный коэффициент сжатия оригинального формата")
    print()
    print("RAW файлы сохранены в папку raw/")


if __name__ == "__main__":
    os.chdir(Path(__file__).parent)
    main()
