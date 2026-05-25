"""
Энтропия до и после BWT, BWT+MTF для всех тестовых файлов.
Запуск: python plot_entropy_bwt_mtf.py
"""
import os, tempfile
from pathlib import Path
import matplotlib.pyplot as plt
from bwt_sa import bwt_sa_encode_file
from entropy_coding import entropy, mtf_encode

os.chdir(Path(__file__).parent)

TEST_FILES = [
    ("enwik7",            "enwik7"),
    ("russian.txt",       "russian.txt"),
    ("binary_test.bin",   "binary_test.bin"),
    ("raw/лаба1алг1.raw", "RAW цветное"),
    ("raw/лаба1алг2.raw", "RAW grayscale"),
    ("raw/лаба1алг3.raw", "RAW ч/б"),
]

SAMPLE = 20_000  # байт — BWT медленный, берём фрагмент

print(f"{'Файл':<22} {'H исходн.':>10} {'H после BWT':>12} {'H BWT+MTF':>12}")
print("-" * 60)

labels, h_orig_list, h_bwt_list, h_mtf_list = [], [], [], []

for fpath, label in TEST_FILES:
    if not Path(fpath).exists():
        continue

    data = Path(fpath).read_bytes()[:SAMPLE]

    # Исходная энтропия
    h_orig = entropy(data, 1)

    # После BWT
    tmp_in  = tempfile.mktemp()
    tmp_bwt = tempfile.mktemp()
    Path(tmp_in).write_bytes(data)
    bwt_sa_encode_file(tmp_in, tmp_bwt, block_size=SAMPLE)
    bwt_data = Path(tmp_bwt).read_bytes()
    Path(tmp_in).unlink(missing_ok=True)
    Path(tmp_bwt).unlink(missing_ok=True)

    h_bwt = entropy(bwt_data, 1)

    # После BWT + MTF
    mtf_data = mtf_encode(bwt_data)
    h_mtf = entropy(mtf_data, 1)

    print(f"  {label:<20} {h_orig:>10.4f} {h_bwt:>12.4f} {h_mtf:>12.4f}")
    labels.append(label)
    h_orig_list.append(h_orig)
    h_bwt_list.append(h_bwt)
    h_mtf_list.append(h_mtf)

print()

# График
x = range(len(labels))
w = 0.25
plt.figure(figsize=(11, 5))
plt.bar([i - w for i in x], h_orig_list, w, label="Исходные данные", color='steelblue')
plt.bar([i      for i in x], h_bwt_list,  w, label="После BWT",       color='darkorange')
plt.bar([i + w for i in x], h_mtf_list,  w, label="После BWT+MTF",   color='seagreen')

plt.xticks(list(x), labels, rotation=15, ha='right', fontsize=9)
plt.ylabel("Энтропия (бит/байт)")
plt.title(f"Энтропия: исходные данные vs BWT vs BWT+MTF\n(первые {SAMPLE:,} байт каждого файла)")
plt.legend()
plt.grid(True, axis='y', alpha=0.4)
plt.tight_layout()
plt.savefig("entropy_bwt_mtf.png", dpi=120)
plt.show()
print("График сохранён: entropy_bwt_mtf.png")
