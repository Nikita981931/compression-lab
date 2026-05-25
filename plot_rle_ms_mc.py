"""
График: коэффициент сжатия RLE vs Ms и Mc для цветного RAW изображения.
Запуск: python plot_rle_ms_mc.py
"""
import os
from pathlib import Path
import matplotlib.pyplot as plt
from rle import rle_encode_v3

os.chdir(Path(__file__).parent)

RAW_FILE = "raw/лаба1алг1.raw"

if not Path(RAW_FILE).exists():
    print(f"Файл {RAW_FILE} не найден. Запусти image_to_raw.py сначала.")
    exit(1)

# Читаем только пиксельные данные (без 12-байтного заголовка RAW)
raw = Path(RAW_FILE).read_bytes()
data = raw[12:]  # цветное изображение: 3 байта на пиксель
orig = len(data)

print(f"Файл: {RAW_FILE}")
print(f"Размер (без заголовка): {orig:,} байт\n")

# Параметры для перебора
ms_values = [1, 2, 3, 6, 9]   # байт на символ
mc_values = [1, 2]             # байт на управляющее поле

print(f"{'Ms':>4} {'Mc':>4} {'Сжато (байт)':>14} {'Ratio':>8}")
print("-" * 35)

results = {}
for Mc in mc_values:
    ratios = []
    for Ms in ms_values:
        # Обрезаем до кратного Ms
        aligned = data[:len(data) - len(data) % Ms] if len(data) % Ms else data
        try:
            enc = rle_encode_v3(aligned, Ms=Ms, Mc=Mc)
            ratio = len(aligned) / len(enc) if enc else 0
        except Exception:
            ratio = 0
        ratios.append(ratio)
        print(f"  Ms={Ms}  Mc={Mc}  {len(enc) if enc else 0:>14,}  {ratio:>8.3f}")
    results[Mc] = ratios

print()

# График
plt.figure(figsize=(9, 5))
markers = ['o', 's']
colors  = ['steelblue', 'darkorange']

for i, Mc in enumerate(mc_values):
    plt.plot(ms_values, results[Mc], marker=markers[i],
             color=colors[i], label=f"Mc={Mc} байт")

plt.xlabel("Ms — размер символа (байт)")
plt.ylabel("Коэффициент сжатия")
plt.title("RLE: коэффициент сжатия vs Ms и Mc\n(цветное RAW изображение, 3 байта/пиксель)")
plt.xticks(ms_values, [f"Ms={m}" for m in ms_values])
plt.legend()
plt.grid(True, alpha=0.4)
plt.tight_layout()
plt.savefig("rle_ms_mc_color.png", dpi=120)
plt.show()
print("График сохранён: rle_ms_mc_color.png")
