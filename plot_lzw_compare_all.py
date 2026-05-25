"""
График: сравнение сжатия LZW и LZW+HA на всех тестовых файлах включая ч/б.
Запуск: python plot_lzw_compare_all.py
"""
import os, tempfile
from pathlib import Path
import matplotlib.pyplot as plt
from lz import lzw_encode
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

DICT_SIZE = 16384
SAMPLE    = 50_000

print(f"LZW: словарь={DICT_SIZE}, выборка={SAMPLE:,} байт\n")
print(f"{'Файл':<22} {'Оригинал':>10} {'LZW':>10} {'Ratio':>7} {'LZW+HA':>10} {'Ratio':>7}")
print("-" * 72)

labels = []
orig_sizes, lzw_sizes, lzw_ha_sizes = [], [], []
ratios_lzw, ratios_lzw_ha = [], []

for fpath, label in TEST_FILES:
    if not Path(fpath).exists():
        continue
    data = Path(fpath).read_bytes()[:SAMPLE]

    lzw = lzw_encode(data, DICT_SIZE)
    lzw_size = len(lzw)

    t = tempfile.mktemp(suffix='.huf')
    enc, lengths = huffman_encode_canonical(lzw)
    save_huffman_canonical(t, enc, lengths)
    lzw_ha_size = Path(t).stat().st_size
    Path(t).unlink(missing_ok=True)

    r1 = len(data) / lzw_size if lzw_size > 0 else 0
    r2 = len(data) / lzw_ha_size if lzw_ha_size > 0 else 0
    print(f"  {label:<20} {len(data):>10,} {lzw_size:>10,} {r1:>7.3f} {lzw_ha_size:>10,} {r2:>7.3f}")

    labels.append(label)
    orig_sizes.append(len(data))
    lzw_sizes.append(lzw_size)
    lzw_ha_sizes.append(lzw_ha_size)
    ratios_lzw.append(r1)
    ratios_lzw_ha.append(r2)

print()

fig, axes = plt.subplots(1, 2, figsize=(13, 5))

x = range(len(labels))
w = 0.35

bars1 = axes[0].bar([i - w/2 for i in x], ratios_lzw,    w, label="LZW",    color='steelblue')
bars2 = axes[0].bar([i + w/2 for i in x], ratios_lzw_ha, w, label="LZW+HA", color='darkorange')
for bar, r in zip(bars1, ratios_lzw):
    axes[0].text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.01,
                 f'{r:.2f}', ha='center', va='bottom', fontsize=8)
for bar, r in zip(bars2, ratios_lzw_ha):
    axes[0].text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.01,
                 f'{r:.2f}', ha='center', va='bottom', fontsize=8)
axes[0].axhline(1.0, color='red', linestyle='--', linewidth=1)
axes[0].set_ylabel("Коэффициент сжатия")
axes[0].set_title(f"LZW vs LZW+HA (все файлы)\n(словарь={DICT_SIZE})")
axes[0].set_xticks(list(x))
axes[0].set_xticklabels(labels, rotation=15, ha='right', fontsize=9)
axes[0].legend()
axes[0].grid(True, axis='y', alpha=0.4)

axes[1].bar([i - w for i in x], [s/1024 for s in orig_sizes],   w, label="Оригинал", color='grey')
axes[1].bar([i     for i in x], [s/1024 for s in lzw_sizes],    w, label="LZW",      color='steelblue')
axes[1].bar([i + w for i in x], [s/1024 for s in lzw_ha_sizes], w, label="LZW+HA",   color='darkorange')
axes[1].set_ylabel("Размер (КБ)")
axes[1].set_title("Размер: оригинал vs LZW vs LZW+HA")
axes[1].set_xticks(list(x))
axes[1].set_xticklabels(labels, rotation=15, ha='right', fontsize=9)
axes[1].legend()
axes[1].grid(True, axis='y', alpha=0.4)

plt.tight_layout()
plt.savefig("lzw_compare_all.png", dpi=120)
plt.show()
print("График сохранён: lzw_compare_all.png")
