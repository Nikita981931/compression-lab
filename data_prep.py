from pathlib import Path


def prepare_all():
    """Проверяет наличие тестовых файлов."""
    required = [
        ("enwik7",              "Скачай с mattmahoney.net/dc/textdata.html"),
        ("images/лаба1алг1.jpg", "Цветное изображение"),
        ("images/лаба1алг2.jpeg","Grayscale изображение"),
        ("images/лаба1алг3.jpeg","Ч/б изображение"),
        ("raw/лаба1алг1.raw",   "Запусти image_to_raw.py"),
        ("raw/лаба1алг2.raw",   "Запусти image_to_raw.py"),
        ("raw/лаба1алг3.raw",   "Запусти image_to_raw.py"),
    ]
    all_ok = True
    for path, hint in required:
        p = Path(path)
        if p.exists():
            print(f"  OK  {path} ({p.stat().st_size:,} байт)")
        else:
            print(f"  --  {path} НЕ НАЙДЕН — {hint}")
            all_ok = False
    if all_ok:
        print("Все тестовые файлы на месте.")
    return all_ok


if __name__ == "__main__":
    prepare_all()
