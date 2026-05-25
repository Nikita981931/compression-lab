"""
График: сравнение сжатия BWT+MTF+RLE+HA на всех тестовых файлах.
Запуск: python plot_bwt_mtf_rle_ha_compare.py
"""
import os, tempfile
from pathlib import Path
import matplotlib.pyplot as plt
from bwt_sa import bwt_sa_encode_file
from rle import encode_file as rle_encode_file
from entropy_coding import mtf_encode, huffman_encode_canonical, save_huffman_canonical

os.chdir(Path(__file__).parent)

TEST_FILES = [
    ("enwik7",            "enwik7"),
    ("russian.txt",       "russian.txt"),
    ("binary_test.bin",   "binary_test"),
    ("raw/лаба1алг1.raw", "RAW цветное"),
    ("raw/лаба1алг2.raw", "RAW grayscale"),
    ("raw/лаба1алг3.raw", "RAW ч/б"),
]

BWT_BLOCK = 20_000
SAMPLE    = 20_000
MS, MC    = 8, 5

print(f"Выборка: {SAMPLE:,} байт, Ms={MS}, Mc={MC}\n")
print(f"{'Файл':<22} {'Оригинал (байт)':>16} {'BWT+MTF+RLE+HA':>15} {'Ratio':>8}")
print("-" * 65)

labels, ratios, orig_sizes, comp_sizes = [], [], [], []

for fpath, label in TEST_FILES:
    if not Path(fpath).exists():
        continue
    data = Path(fpath).read_bytes()[:SAMPLE]

    # BWT
    t1, t2 = tempfile.mktemp(), tempfile.mktemp()
    Path(t1).write_bytes(data)
    bwt_sa_encode_file(t1, t2, BWT_BLOCK)
    bwt_bytes = Path(t2).read_bytes()
    Path(t1).unlink(missing_ok=True)
    Path(t2).unlink(missing_ok=True)

    # MTF
    mtf_bytes = mtf_encode(bwt_bytes)

    # RLE
    t3, t4 = tempfile.mktemp(), tempfile.mktemp()
    Path(t3).write_bytes(mtf_bytes)
    rle_encode_file(t3, t4, MS, MC)
    rle_bytes = Path(t4).read_bytes()
    Path(t3).unlink(missing_ok=True)
    Path(t4).unlink(missing_ok=True)

    # HA
    t5 = tempfile.mktemp(suffix='.huf')
    enc, lengths = huffman_encode_canonical(rle_bytes)
    save_huffman_canonical(t5, enc, lengths)
    comp_size = Path(t5).stat().st_size
    Path(t5).unlink(missing_ok=True)

    ratio = len(data) / comp_size if comp_size > 0 else 0
    print(f"  {label:<20} {len(data):>16,} {comp_size:>15,} {ratio:>8.3f}")

    labels.append(label)
    ratios.append(ratio)
    orig_sizes.append(len(data))
    comp_sizes.append(comp_size)

print()

fig, axes = plt.subplots(1, 2, figsize=(13, 5))

bars = axes[0].bar(labels, ratios, color='tomato', edgecolor='white')
axes[0].axhline(1.0, color='red', linestyle='--', linewidth=1, label='Ratio = 1')
for bar, r in zip(bars, ratios):
    axes[0].text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.01,
                 f'{r:.3f}', ha='center', va='bottom', fontsize=9)
axes[0].set_ylabel("Коэффициент сжатия")
axes[0].set_title("Коэффициент сжатия BWT+MTF+RLE+HA")
axes[0].set_xticks(range(len(labels)))
axes[0].set_xticklabels(labels, rotation=15, ha='right', fontsize=9)
axes[0].legend()
axes[0].grid(True, axis='y', alpha=0.4)

x = range(len(labels))
w = 0.35
axes[1].bar([i - w/2 for i in x], [s/1024 for s in orig_sizes], w,
            label="Оригинал", color='steelblue')
axes[1].bar([i + w/2 for i in x], [s/1024 for s in comp_sizes], w,
            label="После BWT+MTF+RLE+HA", color='tomato')
axes[1].set_ylabel("Размер (КБ)")
axes[1].set_title("Размер до и после BWT+MTF+RLE+HA")
axes[1].set_xticks(list(x))
axes[1].set_xticklabels(labels, rotation=15, ha='right', fontsize=9)
axes[1].legend()
axes[1].grid(True, axis='y', alpha=0.4)

plt.tight_layout()
plt.savefig("bwt_mtf_rle_ha_compare.png", dpi=120)
plt.show()
print("График сохранён: bwt_mtf_rle_ha_compare.png")
