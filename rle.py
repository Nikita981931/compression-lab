def rle_encode(data: bytes) -> bytes:
    """
    Базовый RLE: 8 бит счётчик + 8 бит символ.
    Пример: 0xCF 0xCF 0xCF 0xCF 0xCF -> 0x05 0xCF
    Максимальная длина серии: 255.
    """
    if not data:
        return b""

    result = []
    i = 0
    while i < len(data):
        current = data[i]
        count = 1
        while i + count < len(data) and data[i + count] == current and count < 255:
            count += 1
        result.append(count)
        result.append(current)
        i += count

    return bytes(result)


def rle_decode(data: bytes) -> bytes:
    """Декодирование базового RLE."""
    if not data:
        return b""

    result = []
    i = 0
    while i < len(data):
        count = data[i]
        symbol = data[i + 1]
        result.extend([symbol] * count)
        i += 2

    return bytes(result)


def rle_encode_v2(data: bytes) -> bytes:
    """
    RLE с флагом неповторяющихся последовательностей.

    Управляющий байт:
      MSB=0 → повторяющаяся серия:  [0ccccccc] [символ]       (count = ccccccc, макс 127)
      MSB=1 → литеральная серия:    [1ccccccc] [б1 б2 ... бN]  (count = ccccccc, макс 127)

    Примеры:
      CF CF CF CF CF           -> 05 CF
      CF CE CF CE CF           -> 85 CF CE CF CE CF
      CF CE CF CE CF CF CF CF CF CF -> 84 CF CE CF CE 06 CF
    """
    if not data:
        return b""

    MAX = 127
    result = []
    i = 0
    n = len(data)

    while i < n:
        # Считаем длину текущей серии повторений
        run_len = 1
        while i + run_len < n and data[i + run_len] == data[i] and run_len < MAX:
            run_len += 1

        if run_len >= 2:
            # Повторяющаяся серия: MSB=0
            result.append(run_len)
            result.append(data[i])
            i += run_len
        else:
            # Литеральная серия: собираем байты пока нет двух одинаковых подряд
            lit_end = i
            while lit_end < n and (lit_end - i) < MAX:
                if lit_end + 1 < n and data[lit_end] == data[lit_end + 1]:
                    break
                lit_end += 1
            lit_len = lit_end - i
            if lit_len == 0:
                lit_len = 1
            # MSB=1
            result.append(0x80 | lit_len)
            result.extend(data[i:i + lit_len])
            i += lit_len

    return bytes(result)


def rle_decode_v2(data: bytes) -> bytes:
    """Декодирование RLE v2 (с литеральными сериями)."""
    if not data:
        return b""

    result = []
    i = 0
    while i < len(data):
        ctrl = data[i]
        i += 1
        count = ctrl & 0x7F  # нижние 7 бит
        if ctrl & 0x80:      # MSB=1 → литералы
            result.extend(data[i:i + count])
            i += count
        else:                # MSB=0 → повторение
            symbol = data[i]
            i += 1
            result.extend([symbol] * count)

    return bytes(result)


def rle_encode_v3(data: bytes, Ms: int = 1, Mc: int = 1) -> bytes:
    """
    RLE с параметрами Ms и Mc + поддержка литеральных серий.

    Ms  — размер одного символа в байтах (1=обычный, 2=двухбайтный, 3=RGB и т.д.)
    Mc  — размер управляющего поля в байтах (1 или 2)

    Управляющее поле (Mc байт, big-endian):
      MSB=0 → повторение:  [count] [Ms байт символа]
      MSB=1 → литералы:   [count | flag] [count * Ms байт]

    Максимальный count = 2^(Mc*8 - 1) - 1
      Mc=1: макс 127
      Mc=2: макс 32767

    Примеры (Ms=2, Mc=1):
      CF CE CF CE CF CE -> 03 CF CE
    Примеры (Ms=3, Mc=1):
      CF CE CF CF CE CF -> 02 CF CE CF
    """
    if not data:
        return b""

    n = len(data)
    assert n % Ms == 0, f"Длина данных ({n}) не кратна Ms ({Ms})"

    MAX_COUNT = (1 << (Mc * 8 - 1)) - 1
    FLAG_BIT  = 1 << (Mc * 8 - 1)
    num_syms  = n // Ms

    def get_sym(idx: int) -> bytes:
        return data[idx * Ms:(idx + 1) * Ms]

    def write_ctrl(count: int, is_literal: bool):
        ctrl = (FLAG_BIT | count) if is_literal else count
        result.extend(ctrl.to_bytes(Mc, "big"))

    result = []
    i = 0
    while i < num_syms:
        sym = get_sym(i)

        # Считаем длину серии повторений
        run = 1
        while i + run < num_syms and get_sym(i + run) == sym and run < MAX_COUNT:
            run += 1

        if run >= 2:
            write_ctrl(run, False)
            result.extend(sym)
            i += run
        else:
            # Собираем литеральную серию
            end = i
            while end < num_syms and (end - i) < MAX_COUNT:
                if end + 1 < num_syms and get_sym(end) == get_sym(end + 1):
                    break
                end += 1
            lit = max(end - i, 1)
            write_ctrl(lit, True)
            for k in range(i, i + lit):
                result.extend(get_sym(k))
            i += lit

    return bytes(result)


def rle_decode_v3(data: bytes, Ms: int = 1, Mc: int = 1) -> bytes:
    """Декодирование RLE v3."""
    if not data:
        return b""

    FLAG_BIT = 1 << (Mc * 8 - 1)
    MASK     = FLAG_BIT - 1

    result = []
    i = 0
    while i < len(data):
        ctrl       = int.from_bytes(data[i:i + Mc], "big")
        i         += Mc
        is_literal = bool(ctrl & FLAG_BIT)
        count      = ctrl & MASK

        if is_literal:
            result.extend(data[i:i + count * Ms])
            i += count * Ms
        else:
            sym = data[i:i + Ms]
            i  += Ms
            for _ in range(count):
                result.extend(sym)

    return bytes(result)


def rle_encode_utf8(text: str) -> bytes:
    """
    Решение UTF-8 проблемы.

    Проблема: UTF-8 — переменная длина (1-4 байта на символ).
      При Ms=1 повторяющиеся кириллические символы не сжимаются:
        "аааа" = D0 B0 D0 B0 D0 B0 D0 B0 — D0 и B0 чередуются, серий нет.
      При Ms=2 сломается на смешанном тексте ("а hello а" — 11 байт, не делится на 2).

    Решение: конвертируем UTF-8 → UTF-32 (фиксированные 4 байта на символ),
    применяем RLE с Ms=4, при декодировании конвертируем обратно в UTF-8.
    """
    utf32 = text.encode("utf-32-be")   # 4 байта на каждый символ, без BOM
    return rle_encode_v3(utf32, Ms=4, Mc=1)


def rle_decode_utf8(data: bytes) -> str:
    """Декодирование RLE-сжатого UTF-8 текста."""
    utf32 = rle_decode_v3(data, Ms=4, Mc=1)
    return utf32.decode("utf-32-be")


# ============================================================
# Файловый I/O с битовым уровнем (Ms и Mc в БИТАХ)
# Используется в main.py
# ============================================================
import struct as _struct


class BitWriter:
    def __init__(self):
        self._buf, self._bits, self._bytes = 0, 0, bytearray()

    def write_bits(self, value: int, n: int):
        self._buf |= (value & ((1 << n) - 1)) << self._bits
        self._bits += n
        while self._bits >= 8:
            self._bytes.append(self._buf & 0xFF)
            self._buf >>= 8
            self._bits -= 8

    def flush(self) -> bytes:
        if self._bits > 0:
            self._bytes.append(self._buf & 0xFF)
        return bytes(self._bytes)


class BitReader:
    def __init__(self, data: bytes):
        self._data, self._pos, self._buf, self._bits = data, 0, 0, 0

    def read_bits(self, n: int) -> int:
        while self._bits < n:
            if self._pos >= len(self._data):
                raise EOFError("Недостаточно бит")
            self._buf |= self._data[self._pos] << self._bits
            self._pos += 1
            self._bits += 8
        value = self._buf & ((1 << n) - 1)
        self._buf >>= n
        self._bits -= n
        return value


def _rle_encode_bits(data: bytes, Ms: int, Mc: int) -> bytes:
    """RLE кодирование где Ms и Mc в БИТАХ."""
    original_bits = len(data) * 8
    padded_bits = original_bits + ((-original_bits) % Ms) if original_bits % Ms else original_bits
    if padded_bits > original_bits:
        data = data + b'\x00' * ((padded_bits - original_bits + 7) // 8)

    num_symbols = padded_bits // Ms
    reader = BitReader(data)
    symbols = [reader.read_bits(Ms) for _ in range(num_symbols)]

    max_len = (1 << (Mc - 1)) - 1
    writer = BitWriter()
    i, n = 0, len(symbols)
    while i < n:
        if i + 1 < n and symbols[i] == symbols[i + 1]:
            j = i
            while j < n and symbols[j] == symbols[i] and (j - i) < max_len:
                j += 1
            writer.write_bits(j - i, Mc)
            writer.write_bits(symbols[i], Ms)
            i = j
        else:
            start = i
            while i < n and (i - start) < max_len:
                if i + 1 < n and symbols[i] == symbols[i + 1]:
                    break
                i += 1
            count = i - start
            if count == 0:
                count, i = 1, i + 1
            writer.write_bits((1 << (Mc - 1)) | count, Mc)
            for k in range(start, start + count):
                writer.write_bits(symbols[k], Ms)
    return writer.flush()


def _rle_decode_bits(encoded: bytes, Ms: int, Mc: int) -> bytes:
    """RLE декодирование где Ms и Mc в БИТАХ."""
    reader = BitReader(encoded)
    writer = BitWriter()
    mask = (1 << (Mc - 1))
    try:
        while True:
            ctrl = reader.read_bits(Mc)
            is_literal = bool(ctrl & mask)
            length = ctrl & (mask - 1)
            if is_literal:
                for _ in range(length):
                    writer.write_bits(reader.read_bits(Ms), Ms)
            else:
                sym = reader.read_bits(Ms)
                for _ in range(length):
                    writer.write_bits(sym, Ms)
    except EOFError:
        pass
    return writer.flush()


def encode_file(input_path: str, output_path: str, Ms: int = 8, Mc: int = 5):
    """Читает файл, кодирует RLE (Ms/Mc в битах), записывает с заголовком."""
    data = open(input_path, 'rb').read()
    original_bits = len(data) * 8
    encoded = _rle_encode_bits(data, Ms, Mc)
    with open(output_path, 'wb') as f:
        f.write(bytes([Ms, Mc]))
        f.write(_struct.pack('<I', original_bits))
        f.write(encoded)


def decode_file(input_path: str, output_path: str):
    """Читает .rle файл (заголовок Ms/Mc в битах), декодирует, записывает."""
    with open(input_path, 'rb') as f:
        Ms, Mc = f.read(1)[0], f.read(1)[0]
        original_bits = _struct.unpack('<I', f.read(4))[0]
        encoded = f.read()
    decoded = _rle_decode_bits(encoded, Ms, Mc)
    # Обрезаем до исходной длины
    full_bytes = original_bits // 8
    remainder = original_bits % 8
    result = bytearray(decoded[:full_bytes])
    if remainder and full_bytes < len(decoded):
        result.append(decoded[full_bytes] & ((1 << remainder) - 1))
    open(output_path, 'wb').write(bytes(result))


# --- Тесты ---
if __name__ == "__main__":
    print("=== Базовый RLE (v1) ===\n")
    v1_tests = [
        (bytes([0xCF, 0xCF, 0xCF, 0xCF, 0xCF]), "5 одинаковых"),
        (bytes([0xCF, 0xCE, 0xCF, 0xCE, 0xCF]), "чередование"),
        (bytes([0xAA]),                           "1 символ"),
        (bytes([0xAA] * 255),                     "серия 255"),
        (bytes([0xAA] * 256),                     "серия 256 (разбивается)"),
        (b"Hello",                                "ASCII"),
    ]
    for original, label in v1_tests:
        encoded = rle_encode(original)
        decoded = rle_decode(encoded)
        ratio = len(encoded) / len(original)
        ok = "OK" if decoded == original else "FAIL"
        print(f"[{label}]")
        if len(original) <= 20:
            print(f"  Вход    : {original.hex(' ')}")
            print(f"  Encoded : {encoded.hex(' ')}")
        print(f"  {len(original)} -> {len(encoded)} байт  ratio={ratio:.2f}  [{ok}]")
        print()

    print("=== RLE v2 (с литеральными сериями) ===\n")

    # Примеры из задания
    v2_tests = [
        (bytes([0xCF, 0xCF, 0xCF, 0xCF, 0xCF]),
         "CF CF CF CF CF -> ожидаем: 05 CF"),
        (bytes([0xCF, 0xCE, 0xCF, 0xCE, 0xCF]),
         "CF CE CF CE CF -> ожидаем: 85 CF CE CF CE CF"),
        (bytes([0xCF, 0xCE, 0xCF, 0xCE, 0xCF, 0xCF, 0xCF, 0xCF, 0xCF, 0xCF]),
         "CF CE CF CE + 6xCF -> ожидаем: 84 CF CE CF CE 06 CF"),
        (bytes([0xAA] * 127),  "серия 127 (макс для v2)"),
        (bytes([0xAA] * 128),  "серия 128 (разбивается)"),
        (b"Hello World",       "ASCII строка"),
    ]

    for original, label in v2_tests:
        encoded = rle_encode_v2(original)
        decoded = rle_decode_v2(encoded)
        ratio = len(encoded) / len(original)
        ok = "OK" if decoded == original else "FAIL"
        print(f"[{label}]")
        if len(original) <= 20:
            print(f"  Вход    : {original.hex(' ')}")
            print(f"  Encoded : {encoded.hex(' ')}")
        print(f"  {len(original)} -> {len(encoded)} байт  ratio={ratio:.2f}  [{ok}]")
        print()

    print("=== Сравнение v1 vs v2 на чередовании ===\n")
    alternating = bytes([0xCF, 0xCE] * 50)  # 100 байт
    e1 = rle_encode(alternating)
    e2 = rle_encode_v2(alternating)
    print(f"Чередование 100 байт:")
    print(f"  v1: {len(alternating)} -> {len(e1)} байт (ratio={len(e1)/len(alternating):.2f})")
    print(f"  v2: {len(alternating)} -> {len(e2)} байт (ratio={len(e2)/len(alternating):.2f})")

    print()
    print("=== RLE v3 (параметры Ms и Mc) ===\n")

    v3_tests = [
        # (данные, Ms, Mc, описание)
        (bytes([0xCF, 0xCE] * 3,              ), 2, 1, "Ms=2: CF CE CF CE CF CE -> ожидаем: 03 CF CE"),
        (bytes([0xCF, 0xCE, 0xCF] * 2,        ), 3, 1, "Ms=3: CF CE CF CF CE CF -> ожидаем: 02 CF CE CF"),
        (bytes([0xCF] * 6,                     ), 1, 1, "Ms=1 Mc=1: 6 одинаковых"),
        (bytes([0xCF, 0xCE] * 100,             ), 2, 1, "Ms=2: 200 байт чередования"),
        (bytes([0xAA, 0xBB] * 200,             ), 2, 2, "Ms=2 Mc=2: 400 байт чередования"),
        # Цветной пиксель (3 байта = 1 RGB символ)
        (bytes([0xFF, 0x00, 0x00] * 5 +
               [0x00, 0xFF, 0x00] * 3,        ), 3, 1, "Ms=3: 5 красных + 3 зелёных пикселя"),
    ]

    for data, Ms, Mc, label in v3_tests:
        encoded = rle_encode_v3(data, Ms, Mc)
        decoded = rle_decode_v3(encoded, Ms, Mc)
        ratio   = len(encoded) / len(data)
        ok      = "OK" if decoded == data else "FAIL"
        print(f"[{label}]")
        if len(data) <= 24:
            print(f"  Вход    : {data.hex(' ')}")
            print(f"  Encoded : {encoded.hex(' ')}")
        print(f"  {len(data)} -> {len(encoded)} байт  ratio={ratio:.2f}  [{ok}]")
        print()
