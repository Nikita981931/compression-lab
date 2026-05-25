"""
График: коэффициент сжатия LZW vs размер словаря для всех тестовых файлов.
Запуск: python plot_lzw_all_files.py
"""
import os
from pathlib import Path
import matplotlib.pyplot as plt
from lz import lzw_encode

os.chdir(Path(__file__).parent)

TEST_FILES = [
    ("enwik7",            "enwik7"),
    ("russian.txt",       "russian.txt"),
    ("binary_test.bin",   "binary_test.bin"),
    ("raw/лаба1алг1.raw", "RAW цветное"),
    ("raw/лаба1алг2.raw", "RAW grayscale"),
    ("raw/лаба1алг3.raw", "RAW ч/б"),
]

SAMPLE     = 50_000
DICT_SIZES = [512, 1024, 2048, 4096, 8192, 16384, 32768, 65536]

print(f"Размер выборки: {SAMPLE:,} байт\n")
print(f"{'Файл':<22} " + " ".join(f"{d:>7}" for d in DICT_SIZES))
print("-" * (22 + 8 * len(DICT_SIZES)))

plt.figure(figsize=(10, 6))

for fpath, label in TEST_FILES:
    if not Path(fpath).exists():
        continue
    data = Path(fpath).read_bytes()[:SAMPLE]
    ratios = []
    for d in DICT_SIZES:
        enc = lzw_encode(data, d)
        ratios.append(len(data) / len(enc) if enc else 0)

    print(f"  {label:<20} " + " ".join(f"{r:>7.3f}" for r in ratios))
    plt.plot(DICT_SIZES, ratios, marker='s', label=label)

print()

plt.xscale('log', base=2)
plt.xlabel("Максимальный размер словаря")
plt.ylabel("Коэффициент сжатия")
plt.title(f"LZW: коэффициент сжатия vs размер словаря\n(первые {SAMPLE:,} байт)")
plt.legend(fontsize=9)
plt.grid(True, which='both', alpha=0.4)
plt.tight_layout()
plt.savefig("lzw_all_files.png", dpi=120)
plt.show()
print("График сохранён: lzw_all_files.png")
