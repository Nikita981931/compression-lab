"""
График: коэффициент сжатия LZSS vs размер буфера для всех тестовых файлов.
Запуск: python plot_lzss_all_files.py
"""
import os
from pathlib import Path
import matplotlib.pyplot as plt
from lz import lzss_encode

os.chdir(Path(__file__).parent)

TEST_FILES = [
    ("enwik7",            "enwik7"),
    ("russian.txt",       "russian.txt"),
    ("binary_test.bin",   "binary_test.bin"),
    ("raw/лаба1алг1.raw", "RAW цветное"),
    ("raw/лаба1алг2.raw", "RAW grayscale"),
    ("raw/лаба1алг3.raw", "RAW ч/б"),
]

SAMPLE    = 20_000
LOOKAHEAD = 16
BUF_SIZES = [64, 128, 256, 512, 1024, 2048, 4096, 8192]

print(f"Размер выборки: {SAMPLE:,} байт, lookahead={LOOKAHEAD}\n")
print(f"{'Файл':<22} " + " ".join(f"{b:>6}" for b in BUF_SIZES))
print("-" * (22 + 7 * len(BUF_SIZES)))

plt.figure(figsize=(10, 6))

for fpath, label in TEST_FILES:
    if not Path(fpath).exists():
        continue
    data = Path(fpath).read_bytes()[:SAMPLE]
    ratios = []
    for buf in BUF_SIZES:
        enc = lzss_encode(data, buf, LOOKAHEAD)
        ratios.append(len(data) / len(enc) if enc else 0)

    print(f"  {label:<20} " + " ".join(f"{r:>6.3f}" for r in ratios))
    plt.plot(BUF_SIZES, ratios, marker='o', label=label)

print()

plt.xscale('log', base=2)
plt.xlabel("Размер буфера поиска (байт)")
plt.ylabel("Коэффициент сжатия")
plt.title(f"LZSS: коэффициент сжатия vs размер буфера\n(первые {SAMPLE:,} байт, lookahead={LOOKAHEAD})")
plt.legend(fontsize=9)
plt.grid(True, which='both', alpha=0.4)
plt.tight_layout()
plt.savefig("lzss_all_files.png", dpi=120)
plt.show()
print("График сохранён: lzss_all_files.png")
