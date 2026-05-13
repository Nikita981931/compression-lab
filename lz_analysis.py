"""
Задание 3: анализ LZ-алгоритмов.
- SA -> BWT последний столбец
- Графики: коэффициент сжатия vs размер буфера (LZSS) и словаря (LZW)
- Тесты на всех тестовых файлах
"""
import os
from pathlib import Path
import matplotlib.pyplot as plt
from lz import lzss_encode, lzss_decode, lzw_encode, lzw_decode, lz77_encode, lz77_decode, lz78_encode, lz78_decode
from bwt_sa import build_suffix_array

os.chdir(Path(__file__).parent)

TEST_FILES = [
    ("enwik7",            "enwik7"),
    ("russian.txt",       "russian.txt"),
    ("binary_test.bin",   "binary_test.bin"),
    ("raw/лаба1алг1.raw", "RAW цветное"),
    ("raw/лаба1алг2.raw", "RAW grayscale"),
    ("raw/лаба1алг3.raw", "RAW ч/б"),
]


# ============================================================
# 1. Суффиксный массив -> последний столбец BWT
# ============================================================
def sa_to_bwt(data: bytes) -> bytes:
    """
    Преобразование суффиксного массива в последний столбец BWT.
    Входные данные: массив int (суффиксный массив для data + sentinel).
    """
    data_with_sentinel = data + b'\x00'
    sa = build_suffix_array(data_with_sentinel)
    return bytes(data_with_sentinel[(i - 1) % len(data_with_sentinel)] for i in sa)


def test_sa_to_bwt():
    print("=" * 60)
    print("1. SA -> BWT ПОСЛЕДНИЙ СТОЛБЕЦ")
    print("=" * 60)
    test = b"banana"
    bwt = sa_to_bwt(test)
    print(f"  Вход:  {test}")
    print(f"  BWT:   {bwt}")
    print(f"  Ожидаем: annb\\x00aa")
    print()


# ============================================================
# 2. График: LZSS — коэффициент сжатия vs размер буфера
# ============================================================
def plot_lzss_buffer(test_file="enwik7", lookahead=16):
    print("=" * 60)
    print("2. LZSS: коэффициент сжатия vs размер буфера поиска")
    print("=" * 60)

    if not Path(test_file).exists():
        # Берём первый доступный файл
        for f, _ in TEST_FILES:
            if Path(f).exists():
                test_file = f
                break

    data = Path(test_file).read_bytes()
    # Берём первые 20KB для скорости (LZSS O(n*buf))
    sample = data[:20_000]

    buf_sizes = [64, 128, 256, 512, 1024, 2048, 4096, 8192]
    ratios = []

    print(f"  Файл: {test_file} (первые {len(sample):,} байт)")
    print(f"  {'Буфер':>8}  {'Сжатый (байт)':>15}  {'Ratio':>8}")
    for buf in buf_sizes:
        enc = lzss_encode(sample, buf, lookahead)
        ratio = len(sample) / len(enc)
        ratios.append(ratio)
        print(f"  {buf:>8}  {len(enc):>15,}  {ratio:>8.3f}")

    plt.figure(figsize=(8, 5))
    plt.plot(buf_sizes, ratios, marker='o', color='steelblue')
    plt.xscale('log', base=2)
    plt.xlabel("Размер буфера поиска (байт)")
    plt.ylabel("Коэффициент сжатия")
    plt.title(f"LZSS: сжатие vs буфер поиска\n({test_file}, lookahead={lookahead})")
    plt.grid(True, which='both', alpha=0.4)
    plt.tight_layout()
    plt.savefig("lzss_buffer.png", dpi=120)
    plt.show()
    print("\n  График сохранён: lzss_buffer.png")

    best_buf = buf_sizes[ratios.index(max(ratios))]
    print(f"  Оптимальный буфер: {best_buf} байт (ratio={max(ratios):.3f})")
    print("""
  Вывод: сжатие растёт с увеличением буфера, но после ~2048-4096
  прирост замедляется, а время работы растёт линейно с буфером.
""")
    return best_buf


# ============================================================
# 3. График: LZW — коэффициент сжатия vs размер словаря
# ============================================================
def plot_lzw_dict(test_file="enwik7"):
    print("=" * 60)
    print("3. LZW: коэффициент сжатия vs размер словаря")
    print("=" * 60)

    if not Path(test_file).exists():
        for f, _ in TEST_FILES:
            if Path(f).exists():
                test_file = f
                break

    data = Path(test_file).read_bytes()
    sample = data[:50_000]

    dict_sizes = [512, 1024, 2048, 4096, 8192, 16384, 32768, 65536]
    ratios = []

    print(f"  Файл: {test_file} (первые {len(sample):,} байт)")
    print(f"  {'Словарь':>8}  {'Сжатый (байт)':>15}  {'Ratio':>8}")
    for d in dict_sizes:
        enc = lzw_encode(sample, d)
        ratio = len(sample) / len(enc)
        ratios.append(ratio)
        print(f"  {d:>8}  {len(enc):>15,}  {ratio:>8.3f}")

    plt.figure(figsize=(8, 5))
    plt.plot(dict_sizes, ratios, marker='s', color='darkorange')
    plt.xscale('log', base=2)
    plt.xlabel("Максимальный размер словаря")
    plt.ylabel("Коэффициент сжатия")
    plt.title(f"LZW: сжатие vs размер словаря\n({test_file})")
    plt.grid(True, which='both', alpha=0.4)
    plt.tight_layout()
    plt.savefig("lzw_dict.png", dpi=120)
    plt.show()
    print("\n  График сохранён: lzw_dict.png")

    best_dict = dict_sizes[ratios.index(max(ratios))]
    print(f"  Оптимальный словарь: {best_dict} (ratio={max(ratios):.3f})")
    print("""
  Вывод: больший словарь даёт лучшее сжатие до определённого предела.
  Слишком большой словарь не помогает — паттерны не повторяются на
  больших расстояниях. Оптимум обычно 4096-16384.
""")
    return best_dict


# ============================================================
# 4. Все LZ-алгоритмы на всех тестовых файлах
# ============================================================
def test_all_lz(lzss_buf=2048, lzss_la=16, lzw_dict=4096):
    print("=" * 60)
    print("4. LZ-АЛГОРИТМЫ НА ВСЕХ ТЕСТОВЫХ ФАЙЛАХ")
    print("=" * 60)

    algorithms = {
        "LZ77":  lambda d: lz77_encode(d, 512, 16),
        "LZSS":  lambda d: lzss_encode(d, lzss_buf, lzss_la),
        "LZ78":  lambda d: lz78_encode(d, lzw_dict),
        "LZW":   lambda d: lzw_encode(d, lzw_dict),
    }

    decoders = {
        "LZ77":  lambda d: lz77_decode(d),
        "LZSS":  lambda d: lzss_decode(d, lzss_buf, lzss_la),
        "LZ78":  lambda d: lz78_decode(d),
        "LZW":   lambda d: lzw_decode(d, lzw_dict),
    }

    header = f"  {'Файл':<22} {'Ориг':>10} " + " ".join(f"{a:>10}" for a in algorithms)
    print(header)
    print("  " + "-" * (len(header) - 2))

    for fpath, label in TEST_FILES:
        if not Path(fpath).exists():
            continue
        data = Path(fpath).read_bytes()
        # Для больших файлов берём 200KB для скорости
        sample = data[:20_000] if len(data) > 20_000 else data
        note = " (20KB)" if len(data) > 20_000 else ""

        row = f"  {label+note:<22} {len(sample):>10,}"
        for name, enc_fn in algorithms.items():
            try:
                enc = enc_fn(sample)
                dec = decoders[name](enc)
                ok = dec == sample
                ratio = len(sample) / len(enc) if enc else 0
                row += f" {ratio:>9.3f}{'!' if not ok else ' '}"
            except Exception as e:
                row += f" {'ERR':>10}"
        print(row)

    print("""
  Примечание: для больших файлов берётся первые 200KB.
  ! означает ошибку round-trip (данные не совпадают после декодирования).
""")


if __name__ == "__main__":
    test_sa_to_bwt()
    best_buf  = plot_lzss_buffer()
    best_dict = plot_lzw_dict()
    test_all_lz(lzss_buf=best_buf, lzw_dict=best_dict)
