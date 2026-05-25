"""
График: коэффициент сжатия RLE vs Ms и Mc для текста после BWT.
Запуск: python plot_rle_ms_mc_bwt.py
"""
import os, tempfile
from pathlib import Path
import matplotlib.pyplot as plt
from rle import rle_encode_v3
from bwt_sa import bwt_sa_encode_file

os.chdir(Path(__file__).parent)

# Берём первый доступный текстовый файл
TEXT_FILE = None
for candidate in ["enwik7", "russian.txt"]:
    if Path(candidate).exists():
        TEXT_FILE = candidate
        break

if TEXT_FILE is None:
    print("Не найден ни enwik7, ни russian.txt")
    exit(1)

# Берём фрагмент для скорости
data = Path(TEXT_FILE).read_bytes()[:20_000]
print(f"Файл: {TEXT_FILE} (первые {len(data):,} байт)")

# Применяем BWT
tmp_in  = tempfile.mktemp()
tmp_bwt = tempfile.mktemp()
Path(tmp_in).write_bytes(data)
bwt_sa_encode_file(tmp_in, tmp_bwt, block_size=20_000)
bwt_data = Path(tmp_bwt).read_bytes()
Path(tmp_in).unlink(missing_ok=True)
Path(tmp_bwt).unlink(missing_ok=True)

print(f"После BWT: {len(bwt_data):,} байт\n")

ms_values = [1, 2, 3, 4, 6]
mc_values = [1, 2]

print(f"{'Ms':>4} {'Mc':>4} {'Сжато (байт)':>14} {'Ratio':>8}")
print("-" * 35)

results = {}
for Mc in mc_values:
    ratios = []
    for Ms in ms_values:
        aligned = bwt_data[:len(bwt_data) - len(bwt_data) % Ms] if len(bwt_data) % Ms else bwt_data
        try:
            enc = rle_encode_v3(aligned, Ms=Ms, Mc=Mc)
            ratio = len(aligned) / len(enc) if enc else 0
        except Exception:
            ratio = 0
        ratios.append(ratio)
        print(f"  Ms={Ms}  Mc={Mc}  {len(enc) if enc else 0:>14,}  {ratio:>8.3f}")
    results[Mc] = ratios

print()

plt.figure(figsize=(9, 5))
markers = ['o', 's']
colors  = ['steelblue', 'darkorange']

for i, Mc in enumerate(mc_values):
    plt.plot(ms_values, results[Mc], marker=markers[i],
             color=colors[i], label=f"Mc={Mc} байт")

plt.xlabel("Ms — размер символа (байт)")
plt.ylabel("Коэффициент сжатия")
plt.title(f"RLE: коэффициент сжатия vs Ms и Mc\n(текст после BWT, {TEXT_FILE})")
plt.xticks(ms_values, [f"Ms={m}" for m in ms_values])
plt.legend()
plt.grid(True, alpha=0.4)
plt.tight_layout()
plt.savefig("rle_ms_mc_bwt.png", dpi=120)
plt.show()
print("График сохранён: rle_ms_mc_bwt.png")
