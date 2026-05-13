"""
Файловый ввод/вывод для RLE с метаданными.

Формат .rle файла:
  Байты 0-2: магия "RLE"
  Байт  3:   Ms (размер символа в байтах)
  Байт  4:   Mc (размер управляющего поля в байтах)
  Байты 5-8: размер оригинальных данных (uint32, big-endian)
  Байты 9+:  закодированные данные
"""
import struct
import os
from pathlib import Path
from rle import rle_encode_v3, rle_decode_v3

MAGIC = b"RLE"
HEADER_SIZE = 9  # 3 (magic) + 1 (Ms) + 1 (Mc) + 4 (orig_size)


def rle_write(input_path: str, output_path: str, Ms: int = 1, Mc: int = 1):
    """Читает файл, кодирует RLE, записывает с метаданными."""
    data = Path(input_path).read_bytes()

    # Если длина не кратна Ms — обрезаем хвост и запомним его
    remainder = len(data) % Ms
    tail = data[len(data) - remainder:] if remainder else b""
    aligned = data[:len(data) - remainder]

    encoded = rle_encode_v3(aligned, Ms=Ms, Mc=Mc)

    header = MAGIC
    header += struct.pack(">B", Ms)
    header += struct.pack(">B", Mc)
    header += struct.pack(">I", len(data))

    Path(output_path).write_bytes(header + encoded + tail)


def rle_read(input_path: str, output_path: str):
    """Читает .rle файл, декодирует, записывает оригинальные данные."""
    raw = Path(input_path).read_bytes()

    assert raw[:3] == MAGIC, "Не .rle файл"
    Ms        = raw[3]
    Mc        = raw[4]
    orig_size = struct.unpack(">I", raw[5:9])[0]

    remainder = orig_size % Ms
    encoded   = raw[HEADER_SIZE: HEADER_SIZE + (len(raw) - HEADER_SIZE - remainder)]
    tail      = raw[len(raw) - remainder:] if remainder else b""

    decoded = rle_decode_v3(encoded, Ms=Ms, Mc=Mc)
    Path(output_path).write_bytes(decoded + tail)


def compression_ratio(original_path: str, compressed_path: str) -> float:
    orig = Path(original_path).stat().st_size
    comp = Path(compressed_path).stat().st_size
    return orig / comp if comp > 0 else 0.0


# ---------------------------------------------------------------------------
# Тест полного цикла: файл -> encode -> записать -> прочитать -> decode -> файл
# ---------------------------------------------------------------------------
def test_roundtrip(path: str, Ms: int = 1, Mc: int = 1):
    enc_path = path + ".rle"
    dec_path = path + ".dec"
    rle_write(path, enc_path, Ms=Ms, Mc=Mc)
    rle_read(enc_path, dec_path)

    original = Path(path).read_bytes()
    restored = Path(dec_path).read_bytes()
    ok = original == restored

    orig_size = len(original)
    enc_size  = Path(enc_path).stat().st_size
    ratio     = orig_size / enc_size if enc_size > 0 else 0

    print(f"  {'OK' if ok else 'FAIL':<5}  "
          f"{orig_size:>10} -> {enc_size:>10} байт  "
          f"ratio={ratio:.3f}  Ms={Ms} Mc={Mc}")

    # Удаляем временные файлы
    Path(enc_path).unlink(missing_ok=True)
    Path(dec_path).unlink(missing_ok=True)

    return ok, ratio


# ---------------------------------------------------------------------------
# Оценка коэффициента сжатия анализом файла (без реального сжатия)
# ---------------------------------------------------------------------------
def estimate_ratio(data: bytes, Ms: int = 1) -> float:
    """
    Оценка: считаем сколько байт займёт RLE v3 теоретически.
    Проходим по символам и считаем серии/литералы.
    """
    n = len(data)
    if n == 0 or n % Ms != 0:
        return 0.0

    num_syms = n // Ms
    Mc = 1
    encoded_bytes = 0
    i = 0

    while i < num_syms:
        sym = data[i * Ms:(i + 1) * Ms]
        run = 1
        while i + run < num_syms and data[(i+run)*Ms:(i+run+1)*Ms] == sym and run < 127:
            run += 1
        if run >= 2:
            encoded_bytes += Mc + Ms
            i += run
        else:
            end = i
            while end < num_syms and (end - i) < 127:
                if end + 1 < num_syms and data[end*Ms:(end+1)*Ms] == data[(end+1)*Ms:(end+2)*Ms]:
                    break
                end += 1
            lit = max(end - i, 1)
            encoded_bytes += Mc + lit * Ms
            i += lit

    return n / (encoded_bytes + HEADER_SIZE) if encoded_bytes > 0 else 0.0


# ---------------------------------------------------------------------------
# Применяем ко всем тестовым файлам
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    os.chdir(Path(__file__).parent)

    # --- Тест 1: простые строки ---
    print("=" * 60)
    print("ТЕСТ 1: простые байтовые строки")
    print("=" * 60)

    import tempfile

    simple_cases = [
        (bytes([0xAA] * 100),              1, 1, "100 одинаковых байт"),
        (bytes([0xAA, 0xBB] * 50),         1, 1, "чередование Ms=1"),
        (bytes([0xAA, 0xBB] * 50),         2, 1, "чередование Ms=2"),
        (bytes([0xFF, 0x00, 0x00] * 40 +
               [0x00, 0xFF, 0x00] * 40),   3, 1, "RGB пиксели Ms=3"),
        ("аааааа привет мир".encode("utf-8"), 1, 1, "кириллица UTF-8 Ms=1"),
        ("аааааа привет мир".encode("utf-8"), 2, 1, "кириллица UTF-8 Ms=2 (ПРОБЛЕМА)"),
    ]

    for data, Ms, Mc, label in simple_cases:
        if Ms > 1 and len(data) % Ms != 0:
            print(f"  SKIP  [{label}] — длина {len(data)} не делится на Ms={Ms}")
            continue
        with tempfile.NamedTemporaryFile(delete=False, suffix=".bin") as f:
            f.write(data)
            tmp = f.name
        print(f"[{label}]")
        test_roundtrip(tmp, Ms=Ms, Mc=Mc)
        Path(tmp).unlink(missing_ok=True)

    # --- Тест 2: кириллица UTF-8 через UTF-32 (правильное решение) ---
    print()
    print("=" * 60)
    print("ТЕСТ 2: кириллица UTF-8 -> UTF-32 -> RLE Ms=4 (решение проблемы)")
    print("=" * 60)

    from rle import rle_encode_utf8, rle_decode_utf8
    texts = [
        "аааааа привет мир",
        "ааааааааааббббббввввв",
        "Съешь ещё этих мягких французских булок да выпей чаю",
    ]
    for text in texts:
        encoded = rle_encode_utf8(text)
        decoded = rle_decode_utf8(encoded)
        ok = decoded == text
        orig = len(text.encode("utf-8"))
        print(f"  {'OK' if ok else 'FAIL'}  '{text[:30]}...' "
              f"UTF-8={orig}б -> RLE(UTF-32)={len(encoded)}б")

    # --- Тест 3: все тестовые файлы ---
    print()
    print("=" * 60)
    print("ТЕСТ 3: тестовые файлы")
    print("=" * 60)

    test_files = [
        ("images/лаба1алг1.jpg",   1, 1, "цветное JPEG"),
        ("images/лаба1алг2.jpeg",  1, 1, "grayscale JPEG"),
        ("images/лаба1алг3.jpeg",  1, 1, "ч/б JPEG"),
        ("raw/лаба1алг1.raw",      3, 1, "цветное RAW  (Ms=3, RGB)"),
        ("raw/лаба1алг2.raw",      1, 1, "grayscale RAW (Ms=1)"),
        ("raw/лаба1алг3.raw",      1, 1, "ч/б RAW       (Ms=1)"),
    ]

    # enwik7 если есть
    if Path("enwik7").exists():
        test_files.append(("enwik7", 1, 1, "enwik7"))
    if Path("russian.txt").exists():
        test_files.append(("russian.txt", 1, 1, "русский текст"))
    if Path("binary.exe").exists():
        test_files.append(("binary.exe", 1, 1, "бинарный файл"))

    print(f"\n{'Файл':<35} {'Тип':<22} {'Оригинал':>10} {'RLE':>10} {'Ratio':>7} {'Оценка':>7}")
    print("-" * 95)

    for fpath, Ms, Mc, label in test_files:
        if not Path(fpath).exists():
            print(f"  {fpath} — не найден, пропускаю")
            continue
        data = Path(fpath).read_bytes()

        # Теоретическая оценка
        aligned = data[:len(data) - (len(data) % Ms)] if Ms > 1 else data
        est = estimate_ratio(aligned, Ms)

        enc_path = fpath + ".rle"
        dec_path = fpath + ".dec"
        rle_write(fpath, enc_path, Ms=Ms, Mc=Mc)
        rle_read(enc_path, dec_path)

        restored = Path(dec_path).read_bytes()
        ok = restored == data

        orig = Path(fpath).stat().st_size
        enc  = Path(enc_path).stat().st_size
        real_ratio = orig / enc if enc > 0 else 0

        status = "OK" if ok else "FAIL"
        print(f"  [{status}] {fpath:<33} {label:<22} {orig:>10} {enc:>10} {real_ratio:>7.3f} {est:>7.3f}")

        Path(enc_path).unlink(missing_ok=True)
        Path(dec_path).unlink(missing_ok=True)
