import argparse
import os
import sys
import tempfile
from collections import Counter
from pathlib import Path

from rle import encode_file as rle_encode_file, decode_file as rle_decode_file
from bwt_sa import bwt_sa_encode_file, bwt_sa_decode_file
from lz import lzss_encode_file, lzss_decode_file, lzw_encode_file, lzw_decode_file
from image_utils import raw_to_image
import entropy_coding as ec


def _tmp():
    f = tempfile.NamedTemporaryFile(delete=False)
    f.close()
    return f.name


def main():
    parser = argparse.ArgumentParser(description="Компрессор — лабораторная работа")

    # Одиночные алгоритмы
    parser.add_argument('--rle-encode',          metavar='FILE')
    parser.add_argument('--rle-decode',          metavar='FILE')
    parser.add_argument('--huffman-encode',       metavar='FILE')
    parser.add_argument('--huffman-decode',       metavar='FILE')
    parser.add_argument('--mtf-encode',           metavar='FILE')
    parser.add_argument('--mtf-decode',           metavar='FILE')
    parser.add_argument('--arithmetic-encode',    metavar='FILE')
    parser.add_argument('--arithmetic-decode',    metavar='FILE')
    parser.add_argument('--bwt-encode',           metavar='FILE')
    parser.add_argument('--bwt-decode',           metavar='FILE')

    # Составные компрессоры
    parser.add_argument('--bwt-rle-encode',       metavar='FILE')
    parser.add_argument('--bwt-rle-decode',       metavar='FILE')
    parser.add_argument('--bwt-mtf-ha-encode',    metavar='FILE')
    parser.add_argument('--bwt-mtf-ha-decode',    metavar='FILE')
    parser.add_argument('--bwt-mtf-rle-ha-encode',metavar='FILE')
    parser.add_argument('--bwt-mtf-rle-ha-decode',metavar='FILE')
    parser.add_argument('--lzss-encode',          metavar='FILE')
    parser.add_argument('--lzss-decode',          metavar='FILE')
    parser.add_argument('--lzss-ha-encode',       metavar='FILE')
    parser.add_argument('--lzss-ha-decode',       metavar='FILE')
    parser.add_argument('--lzw-encode',           metavar='FILE')
    parser.add_argument('--lzw-decode',           metavar='FILE')
    parser.add_argument('--lzw-ha-encode',        metavar='FILE')
    parser.add_argument('--lzw-ha-decode',        metavar='FILE')

    # Утилиты
    parser.add_argument('--entropy',              metavar='FILE')
    parser.add_argument('--raw2png', nargs=2,     metavar=('RAW', 'PNG'))
    parser.add_argument('--prepare', action='store_true')

    # Параметры
    parser.add_argument('--out',          metavar='FILE',  help='Выходной файл')
    parser.add_argument('--ms',           type=int, default=8,  help='Ms в битах (RLE)')
    parser.add_argument('--mc',           type=int, default=5,  help='Mc в битах (RLE)')
    parser.add_argument('--block-size',   type=int, default=1_048_576)
    parser.add_argument('--search-buf',   type=int, default=2048)
    parser.add_argument('--lookahead',    type=int, default=16)
    parser.add_argument('--dict-size',    type=int, default=4096)
    parser.add_argument('--symbol-size',  type=int, default=1)

    args = parser.parse_args()

    def out_path(default_ext: str) -> str:
        if args.out:
            return args.out
        return str(Path(sys.argv[-1]).with_suffix(default_ext))

    # ---- Одиночные ----
    if args.prepare:
        from data_prep import prepare_all
        prepare_all()

    elif args.rle_encode:
        o = out_path('.rle')
        rle_encode_file(args.rle_encode, o, args.ms, args.mc)
        print(f"RLE: {args.rle_encode} -> {o}")

    elif args.rle_decode:
        o = out_path('.dec')
        rle_decode_file(args.rle_decode, o)
        print(f"RLE decode: {args.rle_decode} -> {o}")

    elif args.huffman_encode:
        o = out_path('.huf')
        data = open(args.huffman_encode, 'rb').read()
        enc, codes = ec.huffman_encode(data)
        ec.save_huffman(o, enc, codes)
        print(f"Huffman: {args.huffman_encode} -> {o}")

    elif args.huffman_decode:
        o = out_path('.dec')
        enc, codes = ec.load_huffman(args.huffman_decode)
        open(o, 'wb').write(ec.huffman_decode(enc, codes))
        print(f"Huffman decode: {args.huffman_decode} -> {o}")

    elif args.mtf_encode:
        o = out_path('.mtf')
        data = open(args.mtf_encode, 'rb').read()
        open(o, 'wb').write(ec.mtf_encode(data))
        print(f"MTF: {args.mtf_encode} -> {o}")

    elif args.mtf_decode:
        o = out_path('.dec')
        data = open(args.mtf_decode, 'rb').read()
        open(o, 'wb').write(ec.mtf_decode(data))
        print(f"MTF decode: {args.mtf_decode} -> {o}")

    elif args.bwt_encode:
        o = out_path('.bwt')
        bwt_sa_encode_file(args.bwt_encode, o, args.block_size)
        print(f"BWT: {args.bwt_encode} -> {o}")

    elif args.bwt_decode:
        o = out_path('.dec')
        bwt_sa_decode_file(args.bwt_decode, o)
        print(f"BWT decode: {args.bwt_decode} -> {o}")

    # ---- BWT + RLE ----
    elif args.bwt_rle_encode:
        o = out_path('.bwt_rle')
        t = _tmp()
        try:
            bwt_sa_encode_file(args.bwt_rle_encode, t, args.block_size)
            rle_encode_file(t, o, args.ms, args.mc)
            print(f"BWT+RLE: {args.bwt_rle_encode} -> {o}")
        finally:
            os.unlink(t)

    elif args.bwt_rle_decode:
        o = out_path('.dec')
        t = _tmp()
        try:
            rle_decode_file(args.bwt_rle_decode, t)
            bwt_sa_decode_file(t, o)
            print(f"BWT+RLE decode: {args.bwt_rle_decode} -> {o}")
        finally:
            os.unlink(t)

    # ---- BWT + MTF + HA ----
    elif args.bwt_mtf_ha_encode:
        o = out_path('.bwt_mtf_ha')
        t1, t2 = _tmp(), _tmp()
        try:
            bwt_sa_encode_file(args.bwt_mtf_ha_encode, t1, args.block_size)
            mtf = ec.mtf_encode(open(t1, 'rb').read())
            enc, codes = ec.huffman_encode(mtf)
            ec.save_huffman(o, enc, codes)
            print(f"BWT+MTF+HA: {args.bwt_mtf_ha_encode} -> {o}")
        finally:
            for t in (t1, t2):
                if os.path.exists(t): os.unlink(t)

    elif args.bwt_mtf_ha_decode:
        o = out_path('.dec')
        t1, t2 = _tmp(), _tmp()
        try:
            enc, codes = ec.load_huffman(args.bwt_mtf_ha_decode)
            bwt_data = ec.mtf_decode(ec.huffman_decode(enc, codes))
            open(t1, 'wb').write(bwt_data)
            bwt_sa_decode_file(t1, o)
            print(f"BWT+MTF+HA decode: {args.bwt_mtf_ha_decode} -> {o}")
        finally:
            for t in (t1, t2):
                if os.path.exists(t): os.unlink(t)

    # ---- BWT + MTF + RLE + HA ----
    elif args.bwt_mtf_rle_ha_encode:
        o = out_path('.bwt_mtf_rle_ha')
        t1, t2, t3 = _tmp(), _tmp(), _tmp()
        try:
            bwt_sa_encode_file(args.bwt_mtf_rle_ha_encode, t1, args.block_size)
            mtf = ec.mtf_encode(open(t1, 'rb').read())
            open(t2, 'wb').write(mtf)
            rle_encode_file(t2, t3, args.ms, args.mc)
            rle_data = open(t3, 'rb').read()
            enc, codes = ec.huffman_encode(rle_data)
            ec.save_huffman(o, enc, codes)
            print(f"BWT+MTF+RLE+HA: {args.bwt_mtf_rle_ha_encode} -> {o}")
        finally:
            for t in (t1, t2, t3):
                if os.path.exists(t): os.unlink(t)

    elif args.bwt_mtf_rle_ha_decode:
        o = out_path('.dec')
        t1, t2, t3 = _tmp(), _tmp(), _tmp()
        try:
            enc, codes = ec.load_huffman(args.bwt_mtf_rle_ha_decode)
            open(t1, 'wb').write(ec.huffman_decode(enc, codes))
            rle_decode_file(t1, t2)
            bwt_data = ec.mtf_decode(open(t2, 'rb').read())
            open(t3, 'wb').write(bwt_data)
            bwt_sa_decode_file(t3, o)
            print(f"BWT+MTF+RLE+HA decode: {args.bwt_mtf_rle_ha_decode} -> {o}")
        finally:
            for t in (t1, t2, t3):
                if os.path.exists(t): os.unlink(t)

    # ---- LZSS ----
    elif args.lzss_encode:
        o = out_path('.lzss')
        lzss_encode_file(args.lzss_encode, o, args.search_buf, args.lookahead)
        print(f"LZSS: {args.lzss_encode} -> {o}")

    elif args.lzss_decode:
        o = out_path('.dec')
        lzss_decode_file(args.lzss_decode, o)
        print(f"LZSS decode: {args.lzss_decode} -> {o}")

    elif args.lzss_ha_encode:
        o = out_path('.lzss_ha')
        t = _tmp()
        try:
            lzss_encode_file(args.lzss_ha_encode, t, args.search_buf, args.lookahead)
            enc, codes = ec.huffman_encode(open(t, 'rb').read())
            ec.save_huffman(o, enc, codes)
            print(f"LZSS+HA: {args.lzss_ha_encode} -> {o}")
        finally:
            os.unlink(t)

    elif args.lzss_ha_decode:
        o = out_path('.dec')
        t = _tmp()
        try:
            enc, codes = ec.load_huffman(args.lzss_ha_decode)
            open(t, 'wb').write(ec.huffman_decode(enc, codes))
            lzss_decode_file(t, o)
            print(f"LZSS+HA decode: {args.lzss_ha_decode} -> {o}")
        finally:
            os.unlink(t)

    # ---- LZW ----
    elif args.lzw_encode:
        o = out_path('.lzw')
        lzw_encode_file(args.lzw_encode, o, args.dict_size)
        print(f"LZW: {args.lzw_encode} -> {o}")

    elif args.lzw_decode:
        o = out_path('.dec')
        lzw_decode_file(args.lzw_decode, o)
        print(f"LZW decode: {args.lzw_decode} -> {o}")

    elif args.lzw_ha_encode:
        o = out_path('.lzw_ha')
        t = _tmp()
        try:
            lzw_encode_file(args.lzw_ha_encode, t, args.dict_size)
            enc, codes = ec.huffman_encode(open(t, 'rb').read())
            ec.save_huffman(o, enc, codes)
            print(f"LZW+HA: {args.lzw_ha_encode} -> {o}")
        finally:
            os.unlink(t)

    elif args.lzw_ha_decode:
        o = out_path('.dec')
        t = _tmp()
        try:
            enc, codes = ec.load_huffman(args.lzw_ha_decode)
            open(t, 'wb').write(ec.huffman_decode(enc, codes))
            lzw_decode_file(t, o)
            print(f"LZW+HA decode: {args.lzw_ha_decode} -> {o}")
        finally:
            os.unlink(t)

    # ---- Утилиты ----
    elif args.entropy:
        data = open(args.entropy, 'rb').read()
        h = ec.entropy(data, args.symbol_size)
        print(f"Энтропия (Ms={args.symbol_size} байт): {h:.4f} бит/символ")

    elif args.raw2png:
        raw_to_image(args.raw2png[0], args.raw2png[1])
        print(f"raw2png: {args.raw2png[0]} -> {args.raw2png[1]}")

    else:
        parser.print_help()


if __name__ == '__main__':
    os.chdir(Path(__file__).parent)
    main()
