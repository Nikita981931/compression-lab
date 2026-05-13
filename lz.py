import struct


# ======================== LZ77 ========================

def lz77_encode(data: bytes, search_buf_size: int = 2048, lookahead_buf_size: int = 16) -> bytes:
    # Формат: флаг-байт + 8 токенов
    # Совпадение (бит=1): 2 байта offset + 1 байт length
    # Литерал  (бит=0): 1 байт
    result = bytearray()
    i = 0
    n = len(data)
    while i < n:
        flags = 0
        buffer = bytearray()
        for bit in range(8):
            if i >= n:
                break
            match_len, match_offset = 0, 0
            start = max(0, i - search_buf_size)
            search_buf = data[start:i]
            max_la = min(lookahead_buf_size, n - i)
            for offset in range(1, len(search_buf) + 1):
                cnt = 0
                while cnt < max_la and cnt < offset and search_buf[-offset + cnt] == data[i + cnt]:
                    cnt += 1
                if cnt > match_len:
                    match_len, match_offset = cnt, offset
            if match_len >= 2:
                flags |= (1 << (7 - bit))
                buffer.extend(struct.pack('>HB', match_offset, match_len))
                i += match_len
            else:
                buffer.append(data[i])
                i += 1
        result.append(flags)
        result.extend(buffer)
    return struct.pack('>HH', search_buf_size, lookahead_buf_size) + bytes(result)


def lz77_decode(encoded: bytes) -> bytes:
    search_buf_size, lookahead_buf_size = struct.unpack('>HH', encoded[:4])
    encoded = encoded[4:]
    result = bytearray()
    i = 0
    n = len(encoded)
    while i < n:
        flags = encoded[i]
        i += 1
        for bit in range(8):
            if i >= n:
                break
            if flags & (1 << (7 - bit)):
                if i + 3 > n:
                    break
                offset, length = struct.unpack('>HB', encoded[i:i + 3])
                i += 3
                start = len(result) - offset
                for j in range(length):
                    result.append(result[start + j])
            else:
                result.append(encoded[i])
                i += 1
    return bytes(result)


# ======================== LZSS ========================

def lzss_encode(data: bytes, search_buf_size: int, lookahead_buf_size: int) -> bytes:
    # Формат ссылки: 2 байта offset (big-endian) + 1 байт length = 3 байта
    # Поддерживает offset до 65535 и length до 255
    result = bytearray()
    i = 0
    n = len(data)
    while i < n:
        flags = 0
        buffer = bytearray()
        for bit in range(8):
            if i >= n:
                break
            match_len, match_offset = 0, 0
            start = max(0, i - search_buf_size)
            search_buf = data[start:i]
            max_la = min(lookahead_buf_size, n - i)
            for offset in range(1, len(search_buf) + 1):
                cnt = 0
                while cnt < max_la and cnt < offset and search_buf[-offset + cnt] == data[i + cnt]:
                    cnt += 1
                if cnt > match_len:
                    match_len, match_offset = cnt, offset
            if match_len >= 2:
                flags |= (1 << (7 - bit))
                buffer.extend(struct.pack('>HB', match_offset, match_len))
                i += match_len
            else:
                buffer.append(data[i])
                i += 1
        result.append(flags)
        result.extend(buffer)
    return bytes(result)


def lzss_decode(encoded: bytes, search_buf_size: int, lookahead_buf_size: int) -> bytes:
    result = bytearray()
    i = 0
    n = len(encoded)
    while i < n:
        flags = encoded[i]
        i += 1
        for bit in range(8):
            if i >= n:
                break
            if flags & (1 << (7 - bit)):
                if i + 3 > n:
                    break
                offset, length = struct.unpack('>HB', encoded[i:i + 3])
                i += 3
                start = len(result) - offset
                for j in range(length):
                    result.append(result[start + j])
            else:
                result.append(encoded[i])
                i += 1
    return bytes(result)


def lzss_encode_file(input_path: str, output_path: str,
                     search_buf_size: int = 2048, lookahead_buf_size: int = 16):
    data = open(input_path, 'rb').read()
    encoded = lzss_encode(data, search_buf_size, lookahead_buf_size)
    with open(output_path, 'wb') as f:
        f.write(struct.pack('<HH', search_buf_size, lookahead_buf_size))
        f.write(encoded)


def lzss_decode_file(input_path: str, output_path: str):
    with open(input_path, 'rb') as f:
        search_buf_size, lookahead_buf_size = struct.unpack('<HH', f.read(4))
        encoded = f.read()
    open(output_path, 'wb').write(lzss_decode(encoded, search_buf_size, lookahead_buf_size))


# ======================== LZ78 ========================
# Ограничение: использует 0x00 как sentinel для последнего элемента,
# поэтому данные, заканчивающиеся на 0x00, могут декодироваться некорректно.

def lz78_encode(data: bytes, max_dict_size: int = 4096) -> bytes:
    # Формат токена: [2 байта index][1 байт has_char][1 байт char если has_char=1]
    dictionary = {b'': 0}
    next_index = 1
    result = bytearray()
    current = b''
    for b in data:
        current += bytes([b])
        if current not in dictionary:
            if next_index < max_dict_size:
                dictionary[current] = next_index
                next_index += 1
            prefix = current[:-1]
            result.extend(struct.pack('<H', dictionary[prefix]))
            result.append(1)           # has_char = True
            result.append(current[-1])
            current = b''
    if current:
        result.extend(struct.pack('<H', dictionary[current]))
        result.append(0)               # has_char = False (конец файла)
    return struct.pack('<H', max_dict_size) + bytes(result)


def lz78_decode(encoded: bytes) -> bytes:
    max_dict_size = struct.unpack('<H', encoded[:2])[0]
    encoded = encoded[2:]
    dictionary = {0: b''}
    next_index = 1
    result = bytearray()
    i = 0
    while i < len(encoded):
        idx = struct.unpack('<H', encoded[i:i + 2])[0]
        i += 2
        has_char = encoded[i]
        i += 1
        if has_char:
            char = encoded[i]
            i += 1
            entry = dictionary[idx] + bytes([char])
        else:
            entry = dictionary[idx]
        result.extend(entry)
        if next_index < max_dict_size:
            dictionary[next_index] = entry
            next_index += 1
    return bytes(result)


# ======================== LZW ========================

def lzw_encode(data: bytes, max_dict_size: int) -> bytes:
    dictionary = {bytes([i]): i for i in range(256)}
    next_index = 256
    result = bytearray()
    current = b''
    for b in data:
        current += bytes([b])
        if current not in dictionary:
            if next_index < max_dict_size:
                dictionary[current] = next_index
                next_index += 1
            result.extend(struct.pack('>I', dictionary[current[:-1]]))
            current = bytes([b])
    if current:
        result.extend(struct.pack('>I', dictionary[current]))
    return bytes(result)


def lzw_decode(encoded: bytes, max_dict_size: int) -> bytes:
    dictionary = {i: bytes([i]) for i in range(256)}
    next_index = 256
    result = bytearray()
    i = 0
    if len(encoded) < 4:
        return b''
    idx = struct.unpack('>I', encoded[i:i + 4])[0]
    i += 4
    prev = dictionary[idx]
    result.extend(prev)
    while i < len(encoded):
        idx = struct.unpack('>I', encoded[i:i + 4])[0]
        i += 4
        if idx in dictionary:
            entry = dictionary[idx]
        elif idx == next_index:
            entry = prev + prev[:1]
        else:
            raise ValueError(f"Некорректный индекс LZW: {idx}")
        result.extend(entry)
        if next_index < max_dict_size:
            dictionary[next_index] = prev + entry[:1]
            next_index += 1
        prev = entry
    return bytes(result)


def lzw_encode_file(input_path: str, output_path: str, max_dict_size: int = 4096):
    data = open(input_path, 'rb').read()
    encoded = lzw_encode(data, max_dict_size)
    with open(output_path, 'wb') as f:
        f.write(struct.pack('<I', max_dict_size))
        f.write(encoded)


def lzw_decode_file(input_path: str, output_path: str):
    with open(input_path, 'rb') as f:
        max_dict_size = struct.unpack('<I', f.read(4))[0]
        encoded = f.read()
    open(output_path, 'wb').write(lzw_decode(encoded, max_dict_size))


if __name__ == "__main__":
    test_data = b"abracadabra abracadabra"

    enc = lzss_encode(test_data, 2048, 16)
    dec = lzss_decode(enc, 2048, 16)
    assert dec == test_data, f"LZSS FAIL: {dec}"
    print("LZSS test passed")

    enc2 = lzw_encode(test_data, 1024 * 1024)
    dec2 = lzw_decode(enc2, 1024 * 1024)
    assert dec2 == test_data, f"LZW FAIL: {dec2}"
    print("LZW test passed")

    enc3 = lz77_encode(test_data)
    dec3 = lz77_decode(enc3)
    assert dec3 == test_data, f"LZ77 FAIL: {dec3}"
    print("LZ77 test passed")
