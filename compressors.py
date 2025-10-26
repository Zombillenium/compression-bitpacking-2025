import math
import struct
from interface import CompressorInterface
from helpers import zigzag_encode, zigzag_decode


# ===============================================================
# Base class with header management
# ===============================================================
class BitPackingBase(CompressorInterface):
    MAGIC = b"BPK1"

    def __init__(self, mode: int):
        self.mode = mode
        self.data = []
        self.k = 0
        self.n = 0
        self.b = 0
        self.overflow_count = 0
        self.offset_overflow = 0
        self.endianness = 0  # 0 = little endian
        self.serialized = b""

    # ---------- Serialization ----------
    def _build_header(self) -> bytes:
        """
        Build 24-byte binary header.
        """
        return struct.pack(
            "<4sBBBBIIIHH",
            self.MAGIC,
            self.mode & 0xFF,
            self.endianness & 0xFF,
            self.k & 0xFF,
            self.b & 0xFF,
            self.n,
            self.overflow_count,
            self.offset_overflow,
            0,  # reserved
            0   # reserved padding
        )

    @classmethod
    def _parse_header(cls, raw: bytes):
        magic, mode, endian, k, b, n, overcnt, offset_overflow, _, _ = struct.unpack(
            "<4sBBBBIIIHH", raw[:24]
        )
        assert magic == cls.MAGIC, "Invalid header magic"
        return {
            "mode": mode,
            "endianness": endian,
            "k": k,
            "b": b,
            "n": n,
            "overflow_count": overcnt,
            "offset_overflow": offset_overflow,
        }

    def serialize(self):
        """
        Return the complete binary representation (header + words).
        """
        words_bytes = b"".join(struct.pack("<I", w & 0xFFFFFFFF) for w in self.data)
        self.serialized = self._build_header() + words_bytes
        return self.serialized

    @classmethod
    def deserialize(cls, raw: bytes):
        """
        Parse header and build the correct subclass with parameters loaded.
        """
        meta = cls._parse_header(raw)
        # determine subclass
        if meta["mode"] == 0:
            obj = BitPackingCrossing()
        elif meta["mode"] == 1:
            obj = BitPackingNoCrossing()
        elif meta["mode"] == 2:
            obj = BitPackingOverflow()
        else:
            raise ValueError("Unknown mode")

        obj.mode = meta["mode"]
        obj.endianness = meta["endianness"]
        obj.k = meta["k"]
        obj.b = meta["b"]
        obj.n = meta["n"]
        obj.overflow_count = meta["overflow_count"]
        obj.offset_overflow = meta["offset_overflow"]

        words = [
            struct.unpack("<I", raw[i:i+4])[0]
            for i in range(24, len(raw), 4)
        ]
        obj.data = words
        return obj


# ===============================================================
# Variant 1 — Crossing allowed
# ===============================================================
class BitPackingCrossing(BitPackingBase):
    def __init__(self):
        super().__init__(mode=0)

    def compress(self, array):
        # encode negatives
        array2 = [zigzag_encode(x) for x in array]
        self.n = len(array2)
        if self.n == 0:
            self.k = 0
        else:
            self.k = max(1, math.ceil(math.log2(max(array2) + 1)))
        bits_total = self.n * self.k
        words_count = math.ceil(bits_total / 32)
        words = [0] * words_count

        bit_pos = 0
        for value in array2:
            pos = bit_pos
            w = pos // 32
            o = pos % 32
            if o + self.k <= 32:
                words[w] |= (value & ((1 << self.k) - 1)) << o
            else:
                low = 32 - o
                words[w] |= (value & ((1 << low) - 1)) << o
                words[w + 1] |= value >> low
            bit_pos += self.k

        self.data = words
        return self.serialize()

    def get(self, i):
        if i < 0 or i >= self.n:
            raise IndexError("Index out of range")
        pos = i * self.k
        w = pos // 32
        o = pos % 32
        if o + self.k <= 32:
            val = (self.data[w] >> o) & ((1 << self.k) - 1)
        else:
            low = 32 - o
            part1 = self.data[w] >> o
            part2 = self.data[w + 1] & ((1 << (self.k - low)) - 1)
            val = (part2 << low) | part1
        # decode negative
        return zigzag_decode(val)

    def decompress(self):
        return [self.get(i) for i in range(self.n)]


# ===============================================================
# Variant 2 — No crossing allowed
# ===============================================================
class BitPackingNoCrossing(BitPackingBase):
    def __init__(self):
        super().__init__(mode=1)

    def compress(self, array):
        array2 = [zigzag_encode(x) for x in array]
        self.n = len(array2)
        if self.n == 0:
            self.k = 0
        else:
            self.k = max(1, math.ceil(math.log2(max(array2) + 1)))
        per_word = 32 // self.k if self.k else 1
        words_count = math.ceil(self.n / per_word)
        words = [0] * words_count
        for i, value in enumerate(array2):
            w = i // per_word
            o = (i % per_word) * self.k
            words[w] |= (value & ((1 << self.k) - 1)) << o

        self.data = words
        return self.serialize()

    def get(self, i):
        if i < 0 or i >= self.n:
            raise IndexError("Index out of range")
        per_word = 32 // self.k
        w = i // per_word
        o = (i % per_word) * self.k
        val = (self.data[w] >> o) & ((1 << self.k) - 1)
        return zigzag_decode(val)

    def decompress(self):
        return [self.get(i) for i in range(self.n)]


# ===============================================================
# Variant 3 — With overflow area
# ===============================================================
class BitPackingOverflow(BitPackingBase):
    def __init__(self):
        super().__init__(mode=2)

    def compress(self, array):
        array2 = [zigzag_encode(x) for x in array]
        self.n = len(array2)
        if self.n == 0:
            self.k = 0
        else:
            max_val = max(array2)
            kprime = max(1, math.ceil(math.log2(max_val + 1)))
            # choose threshold for inline vs overflow
            threshold = 2 ** (kprime - 1)
            inline = []
            overflow = []
            for val in array2:
                if val < threshold:
                    inline.append(("normal", val))
                else:
                    idx = len(overflow)
                    overflow.append(val)
                    inline.append(("overflow", idx))

            self.overflow_count = len(overflow)
            self.b = math.ceil(math.log2(self.overflow_count)) if self.overflow_count > 0 else 1
            self.k = kprime - 1
            slot = 1 + max(self.k, self.b)
            bits_total = self.n * slot
            words_count = math.ceil(bits_total / 32)
            words = [0] * words_count

            bit_pos = 0
            for flag, val in inline:
                if flag == "overflow":
                    code = (1 << (slot - 1)) | val
                else:
                    code = val
                w = bit_pos // 32
                o = bit_pos % 32
                if o + slot <= 32:
                    words[w] |= (code & ((1 << slot) - 1)) << o
                else:
                    low = 32 - o
                    words[w] |= (code & ((1 << low) - 1)) << o
                    words[w + 1] |= code >> low
                bit_pos += slot

            self.offset_overflow = len(words)
            words.extend(overflow)
            self.data = words
        return self.serialize()

    def get(self, i):
        if i < 0 or i >= self.n:
            raise IndexError("Index out of range")
        slot = 1 + max(self.k, self.b)
        pos = i * slot
        w = pos // 32
        o = pos % 32
        if o + slot <= 32:
            code = (self.data[w] >> o) & ((1 << slot) - 1)
        else:
            low = 32 - o
            part1 = self.data[w] >> o
            part2 = self.data[w + 1] & ((1 << (slot - low)) - 1)
            code = (part2 << low) | part1

        flag = (code >> (slot - 1)) & 1
        if flag == 0:
            val = code & ((1 << self.k) - 1)
            return zigzag_decode(val)
        else:
            idx = code & ((1 << (slot - 1)) - 1)
            if self.offset_overflow + idx >= len(self.data):
                raise IndexError("Overflow index out of range")
            val = self.data[self.offset_overflow + idx]
            return zigzag_decode(val)

    def decompress(self):
        return [self.get(i) for i in range(self.n)]
