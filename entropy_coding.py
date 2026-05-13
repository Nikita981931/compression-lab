import math
import struct
import heapq
from collections import Counter


# ---------- Энтропия ----------

def entropy(data: bytes, symbol_size_bytes: int) -> float:
    if symbol_size_bytes < 1 or symbol_size_bytes > 4:
        raise ValueError("symbol_size_bytes должно быть от 1 до 4")
    if len(data) % symbol_size_bytes != 0:
        data = data[:len(data) - len(data) % symbol_size_bytes]
    n = len(data) // symbol_size_bytes
    if n == 0:
        return 0.0
    symbols = []
    for i in range(0, len(data), symbol_size_bytes):
        val = 0
        for b in data[i:i + symbol_size_bytes]:
            val = (val << 8) | b
        symbols.append(val)
    freq = Counter(symbols)
    h = 0.0
    for count in freq.values():
        p = count / n
        h -= p * math.log2(p)
    return h


# ---------- MTF ----------

def mtf_encode(data: bytes) -> bytes:
    alphabet = list(range(256))
    result = []
    for b in data:
        idx = alphabet.index(b)
        result.append(idx)
        alphabet.pop(idx)
        alphabet.insert(0, b)
    return bytes(result)


def mtf_decode(encoded: bytes) -> bytes:
    alphabet = list(range(256))
    result = []
    for idx in encoded:
        b = alphabet[idx]
        result.append(b)
        alphabet.pop(idx)
        alphabet.insert(0, b)
    return bytes(result)


# ---------- Хаффман ----------

def build_huffman_tree(freq: dict):
    heap = [[weight, [char, ""]] for char, weight in freq.items()]
    heapq.heapify(heap)
    while len(heap) > 1:
        lo = heapq.heappop(heap)
        hi = heapq.heappop(heap)
        for pair in lo[1:]:
            pair[1] = '0' + pair[1]
        for pair in hi[1:]:
            pair[1] = '1' + pair[1]
        heapq.heappush(heap, [lo[0] + hi[0]] + lo[1:] + hi[1:])
    return heap[0]


def huffman_encode(data: bytes):
    """Возвращает (encoded_bytes, codes) где codes: {символ: строка битов}"""
    freq = Counter(data)
    if not freq:
        return b'', {}
    # Если только один уникальный символ — задаём код "0"
    if len(freq) == 1:
        sym = next(iter(freq))
        codes = {sym: '0'}
    else:
        tree = build_huffman_tree(freq)
        codes = {char: code for char, code in tree[1:]}
    bit_string = ''.join(codes[b] for b in data)
    padding = (8 - len(bit_string) % 8) % 8
    bit_string += '0' * padding
    encoded_bytes = bytearray([padding])
    for i in range(0, len(bit_string), 8):
        encoded_bytes.append(int(bit_string[i:i + 8], 2))
    return bytes(encoded_bytes), codes


def huffman_decode(encoded: bytes, codes: dict) -> bytes:
    padding = encoded[0]
    data_bits = ''.join(f'{b:08b}' for b in encoded[1:])
    if padding:
        data_bits = data_bits[:-padding]
    reverse_codes = {v: k for k, v in codes.items()}
    result = bytearray()
    current = ''
    for bit in data_bits:
        current += bit
        if current in reverse_codes:
            result.append(reverse_codes[current])
            current = ''
    return bytes(result)


# ---------- Канонические коды Хаффмана ----------

def canonical_codes_from_lengths(lengths: dict) -> dict:
    """
    Строит канонические коды Хаффмана по длинам кодов.

    Алгоритм:
    1. Сортируем символы по длине кода, при равной длине — по символу
    2. Присваиваем коды начиная с 0, при увеличении длины сдвигаем влево
    """
    if not lengths:
        return {}
    sorted_syms = sorted(lengths.items(), key=lambda x: (x[1], x[0]))
    codes = {}
    code = 0
    prev_len = sorted_syms[0][1]
    for sym, length in sorted_syms:
        code <<= (length - prev_len)
        codes[sym] = f'{code:0{length}b}'
        code += 1
        prev_len = length
    return codes


def huffman_encode_canonical(data: bytes):
    """
    Хаффман с каноническими кодами.
    Метаданные: только длины кодов (не сами коды) — экономия места.
    Возвращает (encoded_bytes, lengths) где lengths: {символ: длина кода}
    """
    freq = Counter(data)
    if not freq:
        return b'', {}
    if len(freq) == 1:
        sym = next(iter(freq))
        lengths = {sym: 1}
    else:
        tree = build_huffman_tree(freq)
        regular_codes = {char: code for char, code in tree[1:]}
        lengths = {sym: len(code) for sym, code in regular_codes.items()}

    codes = canonical_codes_from_lengths(lengths)
    bit_string = ''.join(codes[b] for b in data)
    padding = (8 - len(bit_string) % 8) % 8
    bit_string += '0' * padding
    encoded_bytes = bytearray([padding])
    for i in range(0, len(bit_string), 8):
        encoded_bytes.append(int(bit_string[i:i + 8], 2))
    return bytes(encoded_bytes), lengths


def save_huffman_canonical(filename: str, encoded: bytes, lengths: dict):
    """
    Сохраняет только длины кодов (не сами коды).
    Экономия: вместо хранения кода переменной длины — 1 байт длины.
    Формат: [2 байта кол-во символов] [символ 1б][длина 1б] ... [данные]
    """
    with open(filename, 'wb') as f:
        f.write(struct.pack('<H', len(lengths)))
        for sym, length in sorted(lengths.items()):
            f.write(bytes([sym, length]))
        f.write(encoded)


def load_huffman_canonical(filename: str):
    """Загружает канонически сжатый файл."""
    with open(filename, 'rb') as f:
        num = struct.unpack('<H', f.read(2))[0]
        lengths = {}
        for _ in range(num):
            sym, length = f.read(1)[0], f.read(1)[0]
            lengths[sym] = length
        encoded = f.read()
    codes = canonical_codes_from_lengths(lengths)
    return encoded, codes


def huffman_decode_canonical(encoded: bytes, lengths: dict) -> bytes:
    """Декодирование с каноническими кодами."""
    codes = canonical_codes_from_lengths(lengths)
    return huffman_decode(encoded, codes)


def save_huffman(filename: str, encoded: bytes, codes: dict):
    with open(filename, 'wb') as f:
        f.write(struct.pack('<H', len(codes)))
        for sym, code in codes.items():
            f.write(bytes([sym]))
            code_len = len(code)
            f.write(bytes([code_len]))
            code_int = int(code, 2) if code else 0
            n_bytes = max((code_len + 7) // 8, 1)
            f.write(code_int.to_bytes(n_bytes, 'big'))
        f.write(encoded)


def load_huffman(filename: str):
    with open(filename, 'rb') as f:
        num_codes = struct.unpack('<H', f.read(2))[0]
        codes = {}
        for _ in range(num_codes):
            sym = f.read(1)[0]
            code_len = f.read(1)[0]
            n_bytes = max((code_len + 7) // 8, 1)
            code_int = int.from_bytes(f.read(n_bytes), 'big')
            code = f'{code_int:0{code_len}b}' if code_len > 0 else '0'
            codes[sym] = code
        encoded = f.read()
    return encoded, codes


# ---------- Арифметическое кодирование (double) ----------
# Ограничение: работает на строках до ~50-100 символов из-за
# ограниченной точности float64 (53 бита мантисса).

def arithmetic_encode(data: bytes, freq: dict) -> float:
    total = sum(freq.values())
    symbols = sorted(freq.keys())
    cum = {}
    s = 0
    for sym in symbols:
        cum[sym] = s / total
        s += freq[sym]
    low, high = 0.0, 1.0
    for b in data:
        r = high - low
        high = low + r * (cum[b] + freq[b] / total)
        low = low + r * cum[b]
    return (low + high) / 2


def arithmetic_decode(encoded: float, length: int, freq: dict) -> bytes:
    total = sum(freq.values())
    symbols = sorted(freq.keys())
    cum = {}
    s = 0
    for sym in symbols:
        cum[sym] = s / total
        s += freq[sym]
    result = bytearray()
    low, high = 0.0, 1.0
    for _ in range(length):
        r = high - low
        value = (encoded - low) / r
        for sym in symbols:
            p = freq[sym] / total
            if cum[sym] <= value < cum[sym] + p:
                result.append(sym)
                high = low + r * (cum[sym] + p)
                low = low + r * cum[sym]
                break
    return bytes(result)


def save_arithmetic(filename: str, encoded: float, length: int):
    with open(filename, 'wb') as f:
        f.write(struct.pack('<dI', encoded, length))


def load_arithmetic(filename: str):
    with open(filename, 'rb') as f:
        encoded, length = struct.unpack('<dI', f.read(12))
    return encoded, length
