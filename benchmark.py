"""
Итоговая таблица всех компрессоров на всех тестовых файлах.
Запуск: python benchmark.py
"""
import os, tempfile, time
from pathlib import Path
from collections import Counter

os.chdir(Path(__file__).parent)

from rle import encode_file as rle_encode_file, decode_file as rle_decode_file
from bwt_sa import bwt_sa_encode_file, bwt_sa_decode_file
from lz import lzss_encode, lzss_decode, lzw_encode, lzw_decode
from entropy_coding import (
    mtf_encode, mtf_decode,
    huffman_encode_canonical, huffman_decode_canonical,
    save_huffman_canonical, load_huffman_canonical
)

# Параметры на основе исследований
LZSS_BUF  = 4096
LZSS_LA   = 16
LZW_DICT  = 16384
BWT_BLOCK = 400_000   # меньше блок — быстрее для теста
RLE_MS    = 8
RLE_MC    = 5

TEST_FILES = [
    "enwik7",
    "russian.txt",
    "binary_test.bin",
    "raw/лаба1алг1.raw",
    "raw/лаба1алг2.raw",
    "raw/лаба1алг3.raw",
]


def tmp():
    f = tempfile.NamedTemporaryFile(delete=False)
    f.close()
    return f.name


def cleanup(*paths):
    for p in paths:
        try:
            Path(p).unlink(missing_ok=True)
        except:
            pass


def huffman_compress(data: bytes) -> bytes:
    t = tmp()
    enc, lengths = huffman_encode_canonical(data)
    save_huffman_canonical(t, enc, lengths)
    result = Path(t).read_bytes()
    cleanup(t)
    return result


def huffman_decompress(data: bytes) -> bytes:
    t = tmp()
    Path(t).write_bytes(data)
    enc, codes = load_huffman_canonical(t)
    lengths = {sym: len(code) for sym, code in codes.items()}
    result = huffman_decode_canonical(enc, lengths)
    cleanup(t)
    return result


def run_compressor(name: str, data: bytes) -> tuple:
    """Возвращает (compressed_size, ok, seconds)"""
    t_start = time.time()
    try:
        if name == "HA":
            comp = huffman_compress(data)
            dec  = huffman_decompress(comp)

        elif name == "RLE":
            t1, t2, t3 = tmp(), tmp(), tmp()
            Path(t1).write_bytes(data)
            rle_encode_file(t1, t2, RLE_MS, RLE_MC)
            rle_decode_file(t2, t3)
            comp = Path(t2).read_bytes()
            dec  = Path(t3).read_bytes()
            cleanup(t1, t2, t3)

        elif name == "BWT+RLE":
            t1, t2, t3, t4 = tmp(), tmp(), tmp(), tmp()
            Path(t1).write_bytes(data)
            bwt_sa_encode_file(t1, t2, BWT_BLOCK)
            rle_encode_file(t2, t3, RLE_MS, RLE_MC)
            comp = Path(t3).read_bytes()
            rle_decode_file(t3, t4)
            bwt_data = Path(t4).read_bytes()
            t5 = tmp()
            Path(t4).write_bytes(bwt_data)
            bwt_sa_decode_file(t4, t5)
            dec = Path(t5).read_bytes()
            cleanup(t1, t2, t3, t4, t5)

        elif name == "BWT+MTF+HA":
            t1, t2 = tmp(), tmp()
            Path(t1).write_bytes(data)
            bwt_sa_encode_file(t1, t2, BWT_BLOCK)
            bwt_bytes = Path(t2).read_bytes()
            mtf_bytes = mtf_encode(bwt_bytes)
            comp = huffman_compress(mtf_bytes)
            # decode
            dec_mtf = huffman_decompress(comp)
            dec_bwt = mtf_decode(dec_mtf)
            Path(t2).write_bytes(dec_bwt)
            t3 = tmp()
            bwt_sa_decode_file(t2, t3)
            dec = Path(t3).read_bytes()
            cleanup(t1, t2, t3)

        elif name == "BWT+MTF+RLE+HA":
            t1, t2, t3 = tmp(), tmp(), tmp()
            Path(t1).write_bytes(data)
            bwt_sa_encode_file(t1, t2, BWT_BLOCK)
            bwt_bytes = Path(t2).read_bytes()
            mtf_bytes = mtf_encode(bwt_bytes)
            Path(t3).write_bytes(mtf_bytes)
            t4 = tmp()
            rle_encode_file(t3, t4, RLE_MS, RLE_MC)
            rle_bytes = Path(t4).read_bytes()
            comp = huffman_compress(rle_bytes)
            # decode
            dec_rle = huffman_decompress(comp)
            t5 = tmp()
            Path(t4).write_bytes(dec_rle)
            rle_decode_file(t4, t5)
            dec_mtf = Path(t5).read_bytes()
            dec_bwt = mtf_decode(dec_mtf)
            t6 = tmp()
            Path(t2).write_bytes(dec_bwt)
            bwt_sa_decode_file(t2, t6)
            dec = Path(t6).read_bytes()
            cleanup(t1, t2, t3, t4, t5, t6)

        elif name == "LZSS":
            comp = lzss_encode(data, LZSS_BUF, LZSS_LA)
            dec  = lzss_decode(comp, LZSS_BUF, LZSS_LA)

        elif name == "LZSS+HA":
            lzss = lzss_encode(data, LZSS_BUF, LZSS_LA)
            comp = huffman_compress(lzss)
            dec_lzss = huffman_decompress(comp)
            dec = lzss_decode(dec_lzss, LZSS_BUF, LZSS_LA)

        elif name == "LZW":
            comp = lzw_encode(data, LZW_DICT)
            dec  = lzw_decode(comp, LZW_DICT)

        elif name == "LZW+HA":
            lzw  = lzw_encode(data, LZW_DICT)
            comp = huffman_compress(lzw)
            dec_lzw = huffman_decompress(comp)
            dec = lzw_decode(dec_lzw, LZW_DICT)

        else:
            return 0, False, 0.0

        ok = (dec == data)
        return len(comp), ok, time.time() - t_start

    except Exception as e:
        return 0, False, time.time() - t_start


COMPRESSORS = ["HA", "RLE", "BWT+RLE", "BWT+MTF+HA", "BWT+MTF+RLE+HA",
               "LZSS", "LZSS+HA", "LZW", "LZW+HA"]

if __name__ == "__main__":
    print("Параметры:")
    print(f"  BWT блок: {BWT_BLOCK:,} байт")
    print(f"  LZSS буфер: {LZSS_BUF}, lookahead: {LZSS_LA}")
    print(f"  LZW словарь: {LZW_DICT}")
    print()

    for fpath in TEST_FILES:
        if not Path(fpath).exists():
            print(f"Пропуск: {fpath} не найден\n")
            continue

        data = Path(fpath).read_bytes()
        orig = len(data)
        print(f"{'='*70}")
        print(f"Файл: {fpath}  ({orig:,} байт)")
        print(f"{'='*70}")
        print(f"  {'Компрессор':<20} {'Сжато (байт)':>14} {'Ratio':>7} {'OK':>4} {'Сек':>6}")
        print(f"  {'-'*55}")

        for name in COMPRESSORS:
            print(f"  {name:<20} ...", end="\r")
            size, ok, elapsed = run_compressor(name, data)
            ratio = orig / size if size > 0 else 0
            status = "OK" if ok else "FAIL"
            print(f"  {name:<20} {size:>14,} {ratio:>7.3f} {status:>4} {elapsed:>6.1f}s")

        print()

    print("Готово.")
