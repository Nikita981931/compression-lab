"""
График: сравнение сжатия LZSS и LZSS+HA на всех тестовых файлах.
Запуск: python plot_lzss_compare.py
"""
import os, tempfile
from pathlib import Path
import matplotlib.pyplot as plt
from lz import lzss_encode
from entropy_coding import huffman_encode_canonical, save_huffman_canonical

os.chdir(Path(__file__).parent)

TEST_FILES = [
    ("enwik7",            "enwik7"),
    ("russian.txt",       "russian.txt"),
    ("binary_test.bin",   "binary_test"),
    ("raw/лаба1алг1.raw", "RAW цветное"),
    ("raw/лаба1алг2.raw", "RAW grayscale"),
    ("raw/лаба1алг3.raw", "RAW ч/б"),
]

SEARCH_BUF = 4096
LOOKAHEAD  = 16
SAMPLE     = 20_000

print(f"LZSS: буфер={SEARCH_BUF}, lookahead={LOOKAHEAD}, выборка={SAMPLE:,} байт\n")
print(f"{'Файл':<22} {'Оригинал':>10} {'LZSS':>10} {'Ratio':>7} {'LZSS+HA':>10} {'Ratio':>7}")
print("-" * 72)

labels = []
orig_sizes, lzss_sizes, lzss_ha_sizes = [], [], []
ratios_lzss, ratios_lzss_ha = [], []

for fpath, label in TEST_FILES:
    if not Path(fpath).exists():
        continue
    data = Path(fpath).read_bytes()[:SAMPLE]

    # LZSS
    lzss = lzss_encode(data, SEARCH_BUF, LOOKAHEAD)
    lzss_size = len(lzss)

    # LZSS + HA
    t = tempfile.mktemp(suffix='.huf')
    enc, lengths = huffman_encode_canonical(lzss)
    save_huffman_canonical(t, enc, lengths)
    lzss_ha_size = Path(t).stat().st_size
    Path(t).unlink(missing_ok=True)

    r1 = len(data) / lzss_size if lzss_size > 0 else 0
    r2 = len(data) / lzss_ha_size if lzss_ha_size > 0 else 0
    print(f"  {label:<20} {len(data):>10,} {lzss_size:>10,} {r1:>7.3f} {lzss_ha_size:>10,} {r2:>7.3f}")

    labels.append(label)
    orig_sizes.append(len(data))
    lzss_sizes.append(lzss_size)
    lzss_ha_sizes.append(lzss_ha_size)
    ratios_lzss.append(r1)
    ratios_lzss_ha.append(r2)

print()

fig, axes = plt.subplots(1, 2, figsize=(13, 5))

# Левый: коэффициенты сжатия
x = range(len(labels))
w = 0.35
bars1 = axes[0].bar([i - w/2 for i in x], ratios_lzss,    w, label="LZSS",    color='steelblue')
bars2 = axes[0].bar([i + w/2 for i in x], ratios_lzss_ha, w, label="LZSS+HA", color='darkorange')
for bar, r in zip(bars1, ratios_lzss):
    axes[0].text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.01,
                 f'{r:.2f}', ha='center', va='bottom', fontsize=8)
for bar, r in zip(bars2, ratios_lzss_ha):
    axes[0].text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.01,
                 f'{r:.2f}', ha='center', va='bottom', fontsize=8)
axes[0].axhline(1.0, color='red', linestyle='--', linewidth=1)
axes[0].set_ylabel("Коэффициент сжатия")
axes[0].set_title(f"LZSS vs LZSS+HA\n(буфер={SEARCH_BUF}, lookahead={LOOKAHEAD})")
axes[0].set_xticks(list(x))
axes[0].set_xticklabels(labels, rotation=15, ha='right', fontsize=9)
axes[0].legend()
axes[0].grid(True, axis='y', alpha=0.4)

# Правый: размеры
axes[1].bar([i - w for i in x],   [s/1024 for s in orig_sizes],    w, label="Оригинал",  color='grey')
axes[1].bar([i      for i in x],   [s/1024 for s in lzss_sizes],   w, label="LZSS",       color='steelblue')
axes[1].bar([i + w  for i in x],   [s/1024 for s in lzss_ha_sizes],w, label="LZSS+HA",    color='darkorange')
axes[1].set_ylabel("Размер (КБ)")
axes[1].set_title("Размер: оригинал vs LZSS vs LZSS+HA")
axes[1].set_xticks(list(x))
axes[1].set_xticklabels(labels, rotation=15, ha='right', fontsize=9)
axes[1].legend()
axes[1].grid(True, axis='y', alpha=0.4)

plt.tight_layout()
plt.savefig("lzss_compare.png", dpi=120)
plt.show()
print("График сохранён: lzss_compare.png")
