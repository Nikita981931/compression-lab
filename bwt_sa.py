from collections import Counter


def build_suffix_array(data: bytes):
    suffixes = sorted(range(len(data)), key=lambda i: data[i:])
    return suffixes


def bwt_sa_encode_block(data: bytes):
    data = data + b'\x00'
    sa = build_suffix_array(data)
    bwt = bytes(data[(i - 1) % len(data)] for i in sa)
    primary_index = sa.index(0)
    return bwt, primary_index


def bwt_sa_decode_block(bwt_data: bytes, primary_index: int) -> bytes:
    n = len(bwt_data)
    freq = Counter(bwt_data)
    start = {}
    total = 0
    for c in sorted(freq.keys()):
        start[c] = total
        total += freq[c]
    rank = {}
    next_index = [0] * n
    for i, c in enumerate(bwt_data):
        rank.setdefault(c, 0)
        next_index[i] = start[c] + rank[c]
        rank[c] += 1
    result = bytearray()
    i = primary_index
    for _ in range(n):
        i = next_index[i]
        result.append(bwt_data[i])
    result.pop()   # убираем sentinel \x00
    result.reverse()
    return bytes(result)


def bwt_sa_encode_file(input_path: str, output_path: str, block_size: int = 1_048_576):
    with open(input_path, 'rb') as fin, open(output_path, 'wb') as fout:
        fout.write(b'\x00\x00\x00\x00')  # placeholder для block_count
        block_count = 0
        while True:
            block = fin.read(block_size)
            if not block:
                break
            bwt_data, idx = bwt_sa_encode_block(block)
            fout.write(idx.to_bytes(4, 'little'))
            fout.write(len(bwt_data).to_bytes(4, 'little'))
            fout.write(bwt_data)
            block_count += 1
        fout.seek(0)
        fout.write(block_count.to_bytes(4, 'little'))


def bwt_sa_decode_file(input_path: str, output_path: str):
    with open(input_path, 'rb') as fin, open(output_path, 'wb') as fout:
        block_count = int.from_bytes(fin.read(4), 'little')
        for _ in range(block_count):
            idx = int.from_bytes(fin.read(4), 'little')
            length = int.from_bytes(fin.read(4), 'little')
            bwt_data = fin.read(length)
            if len(bwt_data) != length:
                raise ValueError("Некорректный файл BWT")
            fout.write(bwt_sa_decode_block(bwt_data, idx))


if __name__ == "__main__":
    test = b"banana"
    enc, idx = bwt_sa_encode_block(test)
    print("BWT encoded:", enc)
    print("Primary index:", idx)
    dec = bwt_sa_decode_block(enc, idx)
    print("Decoded:", dec)
    assert dec == test, f"FAIL: {dec} != {test}"
    print("Тест пройден.")
