"""
Быстрый бенчмарк только для LZSS и LZW на всех тестовых файлах.
Запуск: python benchmark_lz.py
"""
import os, tempfile, time
from pathlib import Path

os.chdir(Path(__file__).parent)

from lz import lzss_encode, lzss_decode, lzw_encode, lzw_decode
from entropy_coding import (
    huffman_encode_canonical, huffman_decode_canonical,
    save_huffman_canonical, load_huffman_canonical
)

LZSS_BUF = 4096
LZSS_LA  = 16
LZW_DICT = 16384
SAMPLE   = 20_000

TEST_FILES = [
    "enwik7",
    "russian.txt",
    "binary_test.bin",
    "raw/лаба1алг1.raw",
    "raw/лаба1алг2.raw",
    "raw/лаба1алг3.raw",
]


def huffman_compress(data):
    t = tempfile.mktemp(suffix='.huf')
    enc, lengths = huffman_encode_canonical(data)
    save_huffman_canonical(t, enc, lengths)
    result = Path(t).read_bytes()
    Path(t).unlink(missing_ok=True)
    return result


def huffman_decompress(data):
    t = tempfile.mktemp(suffix='.huf')
    Path(t).write_bytes(data)
    enc, codes = load_huffman_canonical(t)
    lengths = {sym: len(code) for sym, code in codes.items()}
    result = huffman_decode_canonical(enc, lengths)
    Path(t).unlink(missing_ok=True)
    return result


COMPRESSORS = ["LZSS", "LZSS+HA", "LZW", "LZW+HA"]

for fpath in TEST_FILES:
    if not Path(fpath).exists():
        print(f"Пропуск: {fpath}\n")
        continue

    data = Path(fpath).read_bytes()[:SAMPLE]
    orig = len(data)
    print(f"{'='*65}")
    print(f"Файл: {fpath}  (выборка {orig:,} байт)")
    print(f"{'='*65}")
    print(f"  {'Компрессор':<16} {'Сжато (байт)':>14} {'Ratio':>7} {'OK':>4} {'Сек':>6}")
    print(f"  {'-'*50}")

    for name in COMPRESSORS:
        t_start = time.time()
        try:
            if name == "LZSS":
                comp = lzss_encode(data, LZSS_BUF, LZSS_LA)
                dec  = lzss_decode(comp, LZSS_BUF, LZSS_LA)
            elif name == "LZSS+HA":
                lzss = lzss_encode(data, LZSS_BUF, LZSS_LA)
                comp = huffman_compress(lzss)
                dec  = lzss_decode(huffman_decompress(comp), LZSS_BUF, LZSS_LA)
            elif name == "LZW":
                comp = lzw_encode(data, LZW_DICT)
                dec  = lzw_decode(comp, LZW_DICT)
            elif name == "LZW+HA":
                lzw  = lzw_encode(data, LZW_DICT)
                comp = huffman_compress(lzw)
                dec  = lzw_decode(huffman_decompress(comp), LZW_DICT)

            ok = "OK" if dec == data else "FAIL"
            ratio = orig / len(comp) if comp else 0
            elapsed = time.time() - t_start
            print(f"  {name:<16} {len(comp):>14,} {ratio:>7.3f} {ok:>4} {elapsed:>6.1f}s")
        except Exception as e:
            print(f"  {name:<16} ERROR: {e}")

    print()

print("Готово.")
