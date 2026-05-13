"""
Задание 2: Энтропия, MTF, Хаффман, арифметическое кодирование.
Запуск: python analysis.py
"""
import os
import tempfile
from pathlib import Path
from collections import Counter

import matplotlib.pyplot as plt

from entropy_coding import (
    entropy, mtf_encode, mtf_decode,
    huffman_encode, huffman_decode, save_huffman, load_huffman
)

os.chdir(Path(__file__).parent)

TEST_FILES = [
    ("enwik7",            "enwik7 (англ.)"),
    ("russian.txt",       "russian.txt (рус.)"),
    ("binary_test.bin",   "binary_test.bin"),
    ("raw/лаба1алг1.raw", "RAW цветное"),
    ("raw/лаба1алг2.raw", "RAW grayscale"),
    ("raw/лаба1алг3.raw", "RAW ч/б"),
]


# ============================================================
# 1. Энтропия vs длина символа
# ============================================================
def plot_entropy(files=TEST_FILES):
    print("=" * 60)
    print("1. ЭНТРОПИЯ vs ДЛИНА СИМВОЛА")
    print("=" * 60)

    sizes = [1, 2, 3, 4]
    plt.figure(figsize=(10, 5))

    for fpath, label in files:
        if not Path(fpath).exists():
            print(f"  Пропуск: {fpath} не найден")
            continue
        data = Path(fpath).read_bytes()
        # Для enwik7 — фильтруем байты > 127 (оставляем ASCII)
        if "enwik" in fpath:
            data = bytes(b for b in data if b <= 127)
            label += " (ASCII)"

        entropies = []
        print(f"\n  {label}:")
        print(f"  {'Ms':>4}  {'Символов':>10}  {'Уник.':>8}  {'H (бит/сим)':>13}  {'Макс':>6}")
        for Ms in sizes:
            aligned = data[:len(data) - len(data) % Ms] if Ms > 1 else data
            h = entropy(aligned, Ms)
            n = len(aligned) // Ms
            u = len(set(aligned[i*Ms:(i+1)*Ms] for i in range(n)))
            entropies.append(h)
            print(f"  Ms={Ms}  {n:>10,}  {u:>8,}  {h:>13.4f}  {Ms*8:>6}")

        plt.plot(sizes, entropies, marker='o', label=label)

    plt.xlabel("Длина символа Ms (байт)")
    plt.ylabel("Энтропия (бит/символ)")
    plt.title("Зависимость энтропии от длины символа")
    plt.legend(fontsize=8)
    plt.grid(True)
    plt.tight_layout()
    plt.savefig("entropy_vs_Ms.png", dpi=120)
    plt.show()
    print("\n  График сохранён: entropy_vs_Ms.png")

    print("""
  Интерпретация:
  - При Ms=1 английский текст ~4-5 бит/байт из 8 возможных — высокая избыточность
  - При Ms=2,3,4 энтропия растёт, но медленнее чем Ms*8 — символы зависимы
  - Бинарный файл близок к максимуму — данные почти случайны
  - RAW ч/б даёт низкую энтропию — только 0x00 и 0xFF
""")


# ============================================================
# 2. MTF и его влияние на энтропию
# ============================================================
def analyze_mtf(files=TEST_FILES):
    print("=" * 60)
    print("2. ВЛИЯНИЕ MTF НА ЭНТРОПИЮ")
    print("=" * 60)
    print(f"\n  {'Файл':<25} {'H до MTF':>10} {'H после MTF':>12} {'Изменение':>10}")
    print("  " + "-" * 60)

    labels, h_before_list, h_after_list = [], [], []

    for fpath, label in files:
        if not Path(fpath).exists():
            continue
        data = Path(fpath).read_bytes()
        h_before = entropy(data, 1)
        h_after  = entropy(mtf_encode(data), 1)
        delta = h_after - h_before
        sign  = "+" if delta > 0 else ""
        print(f"  {label:<25} {h_before:>10.4f} {h_after:>12.4f} {sign}{delta:>9.4f}")
        labels.append(label)
        h_before_list.append(h_before)
        h_after_list.append(h_after)

    # График
    x = range(len(labels))
    plt.figure(figsize=(10, 5))
    plt.bar([i - 0.2 for i in x], h_before_list, 0.4, label="До MTF")
    plt.bar([i + 0.2 for i in x], h_after_list,  0.4, label="После MTF")
    plt.xticks(list(x), labels, rotation=15, ha='right', fontsize=8)
    plt.ylabel("Энтропия (бит/байт)")
    plt.title("Влияние MTF на энтропию")
    plt.legend()
    plt.tight_layout()
    plt.savefig("mtf_entropy.png", dpi=120)
    plt.show()
    print("\n  График сохранён: mtf_entropy.png")

    print("""
  Интерпретация:
  - MTF снижает энтропию на тексте с повторяющимися символами (после BWT)
  - На случайных данных (бинарный файл) MTF не помогает или даже увеличивает
  - MTF эффективен именно в связке BWT + MTF перед энтропийным кодером
""")


# ============================================================
# 3. Хаффман — сжатие всех тестовых файлов
# ============================================================
def test_huffman(files=TEST_FILES):
    print("=" * 60)
    print("3. ХАФФМАН — КОЭФФИЦИЕНТЫ СЖАТИЯ")
    print("=" * 60)
    print(f"\n  {'Файл':<25} {'Ориг (байт)':>12} {'Хафф (байт)':>12} {'Ratio':>7} {'Roundtrip'}")
    print("  " + "-" * 70)

    for fpath, label in files:
        if not Path(fpath).exists():
            continue
        data = Path(fpath).read_bytes()

        enc, codes = huffman_encode(data)

        # Сохраняем во временный файл и загружаем обратно
        with tempfile.NamedTemporaryFile(delete=False, suffix='.huf') as f:
            tmp = f.name
        try:
            save_huffman(tmp, enc, codes)
            enc2, codes2 = load_huffman(tmp)
            dec = huffman_decode(enc2, codes2)
            ok  = "OK" if dec == data else "FAIL"
            compressed_size = Path(tmp).stat().st_size
        finally:
            Path(tmp).unlink(missing_ok=True)

        ratio = len(data) / compressed_size if compressed_size > 0 else 0
        print(f"  {label:<25} {len(data):>12,} {compressed_size:>12,} {ratio:>7.3f} {ok}")

    print("""
  Хаффман эффективен когда символы имеют разную частоту.
  Для бинарных данных с равномерным распределением сжатие минимально.
""")


# ============================================================
# 4. Арифметическое кодирование — граница точности
# ============================================================
def test_arithmetic():
    print("=" * 60)
    print("4. АРИФМЕТИЧЕСКОЕ КОДИРОВАНИЕ — граница точности float64")
    print("=" * 60)

    from entropy_coding import arithmetic_encode, arithmetic_decode

    text = b"abracadabra"
    freq = dict(Counter(text))

    print(f"\n  Строка: {text}")
    print(f"  {'Длина':>8}  {'low==high':>10}  {'Decode OK':>10}")
    print("  " + "-" * 35)

    for length in [5, 10, 15, 20, 30, 50, 80]:
        sample = (text * (length // len(text) + 1))[:length]
        freq_s = dict(Counter(sample))
        try:
            code = arithmetic_encode(sample, freq_s)
            dec  = arithmetic_decode(code, length, freq_s)
            ok   = "OK" if dec == sample else "FAIL"
        except Exception:
            ok = "ERROR"
            code = float('nan')

        # Проверяем сходимость границ (симулируем)
        low, high = 0.0, 1.0
        total = sum(freq_s.values())
        sym_list = sorted(freq_s.keys())
        cum = {}
        s = 0
        for sym in sym_list:
            cum[sym] = s / total
            s += freq_s[sym]
        collapsed = False
        for b in sample:
            r = high - low
            high = low + r * (cum[b] + freq_s[b] / total)
            low  = low + r * cum[b]
            if low == high:
                collapsed = True
                break

        print(f"  {length:>8}  {'Да' if collapsed else 'Нет':>10}  {ok:>10}")

    print("""
  При длине ~50+ символов границы low и high совпадают в float64.
  Это фундаментальное ограничение — нужна целочисленная арифметика
  с масштабированием (как в реальных реализациях).
""")


# ============================================================
# Запуск всего
# ============================================================
if __name__ == "__main__":
    plot_entropy()
    analyze_mtf()
    test_huffman()
    test_arithmetic()
