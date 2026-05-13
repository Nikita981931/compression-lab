import os, tempfile
from pathlib import Path
os.chdir(Path(__file__).parent)

from entropy_coding import (
    huffman_encode, huffman_decode, save_huffman, load_huffman,
    huffman_encode_canonical, huffman_decode_canonical,
    save_huffman_canonical, load_huffman_canonical
)

files = [
    ("enwik7",          50_000),
    ("russian.txt",     None),
    ("binary_test.bin", None),
    ("raw/лаба1алг3.raw", None),
]

print(f"{'Файл':<25} {'Ориг':>10} {'Обычный':>10} {'Канон.':>10} {'Ratio обыч':>12} {'Ratio кан.':>12} {'OK'}")
print("-" * 90)

for fpath, limit in files:
    if not Path(fpath).exists():
        continue
    data = Path(fpath).read_bytes()
    if limit:
        data = data[:limit]

    # Обычный Хаффман
    t1 = tempfile.mktemp(suffix='.huf')
    enc1, codes1 = huffman_encode(data)
    save_huffman(t1, enc1, codes1)
    size_regular = Path(t1).stat().st_size
    enc1r, codes1r = load_huffman(t1)
    dec1 = huffman_decode(enc1r, codes1r)
    Path(t1).unlink()

    # Канонический Хаффман
    t2 = tempfile.mktemp(suffix='.huf')
    enc2, lengths2 = huffman_encode_canonical(data)
    save_huffman_canonical(t2, enc2, lengths2)
    size_canonical = Path(t2).stat().st_size
    enc2r, codes2r = load_huffman_canonical(t2)
    dec2 = huffman_decode_canonical(enc2r, lengths2)
    Path(t2).unlink()

    ok = "OK" if (dec1 == data and dec2 == data) else "FAIL"
    r1 = len(data) / size_regular
    r2 = len(data) / size_canonical

    name = Path(fpath).name + (f"[{limit//1000}KB]" if limit else "")
    print(f"{name:<25} {len(data):>10,} {size_regular:>10,} {size_canonical:>10,} {r1:>12.3f} {r2:>12.3f} {ok}")

print()
print("Канонический Хаффман компактнее за счёт метаданных:")
print("  Обычный: хранит код каждого символа (переменная длина)")
print("  Канонический: хранит только длину кода (1 байт на символ)")
