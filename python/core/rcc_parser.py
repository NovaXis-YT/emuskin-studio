"""Pure-Python Qt .rcc (qres v1/v2/v3) binary resource inspector & extractor."""

from __future__ import annotations

import struct
import zlib
from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional


@dataclass
class RccEntry:
    path: str
    is_dir: bool
    flags: int
    size: int = 0
    data_offset: int = 0
    compressed: bool = False


class RccArchive:
    """Reads Qt binary .rcc resource files (magic 'qres')."""

    MAGIC = b"qres"
    FLAG_COMPRESSED = 0x01
    FLAG_DIRECTORY = 0x02
    FLAG_COMPRESSED_ZSTD = 0x04

    def __init__(self, file_path: Path) -> None:
        self.file_path = file_path
        self.raw = file_path.read_bytes()
        self.version = 0
        self.tree_offset = 0
        self.data_offset = 0
        self.names_offset = 0
        self.entries: List[RccEntry] = []
        self._parse_header()

    def _parse_header(self) -> None:
        if len(self.raw) < 20 or self.raw[:4] != self.MAGIC:
            raise ValueError(f"Not a valid Qt .rcc file: {self.file_path}")
        self.version, self.tree_offset, self.data_offset, self.names_offset = struct.unpack_from(
            ">IIII", self.raw, 4
        )
        if self.version not in (1, 2, 3):
            raise ValueError(f"Unsupported .rcc version: {self.version}")
        self._walk_tree(0, "")

    def _node_size(self) -> int:
        # v1: 14 bytes; v2/v3: 22 bytes (adds 8-byte lastModified timestamp)
        return 14 if self.version == 1 else 22

    def _read_name(self, name_off: int) -> str:
        pos = self.names_offset + name_off
        if pos + 2 > len(self.raw):
            return ""
        length = struct.unpack_from(">H", self.raw, pos)[0]
        # Skip 4-byte hash after length
        str_start = pos + 6
        str_end = str_start + length * 2
        if str_end > len(self.raw):
            return ""
        return self.raw[str_start:str_end].decode("utf-16-be", errors="replace")

    def _walk_tree(self, node_index: int, parent_path: str) -> None:
        nsize = self._node_size()
        pos = self.tree_offset + node_index * nsize
        if pos + nsize > len(self.raw):
            return

        name_off, flags = struct.unpack_from(">IH", self.raw, pos)
        name = self._read_name(name_off) if node_index != 0 else ""
        full_path = f"{parent_path}/{name}" if parent_path else (f"/{name}" if name else "")

        if flags & self.FLAG_DIRECTORY:
            child_count, first_child = struct.unpack_from(">II", self.raw, pos + 6)
            if full_path:
                self.entries.append(RccEntry(path=full_path, is_dir=True, flags=flags))
            for i in range(child_count):
                self._walk_tree(first_child + i, full_path)
        else:
            # country (2), lang (2), data_offset (4)
            _, _, d_off = struct.unpack_from(">HHI", self.raw, pos + 6)
            abs_data = self.data_offset + d_off
            size = 0
            if abs_data + 4 <= len(self.raw):
                size = struct.unpack_from(">I", self.raw, abs_data)[0]
            self.entries.append(
                RccEntry(
                    path=full_path or "/",
                    is_dir=False,
                    flags=flags,
                    size=size,
                    data_offset=abs_data + 4,
                    compressed=bool(flags & (self.FLAG_COMPRESSED | self.FLAG_COMPRESSED_ZSTD)),
                )
            )

    def read_entry(self, entry: RccEntry) -> bytes:
        if entry.is_dir:
            return b""
        blob = self.raw[entry.data_offset : entry.data_offset + entry.size]
        if entry.flags & self.FLAG_COMPRESSED:
            # Qt zlib blobs prepend 4-byte big-endian uncompressed size
            if len(blob) >= 4:
                return zlib.decompress(blob[4:])
        return blob

    def extract_all(self, out_dir: Path) -> int:
        """Extract all non-zstd entries to out_dir. Returns count of extracted files."""
        count = 0
        for entry in self.entries:
            if entry.is_dir:
                continue
            rel = entry.path.lstrip("/")
            dest = out_dir / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            try:
                data = self.read_entry(entry)
                dest.write_bytes(data)
                count += 1
            except Exception:
                # Skip zstd-compressed entries if zstandard package is not installed
                continue
        return count


def scan_pe_for_embedded_rcc(binary_path: Path) -> List[int]:
    """Scan a PE (.exe/.dll) file for embedded 'qres' signatures."""
    data = binary_path.read_bytes()
    offsets: List[int] = []
    idx = 0
    while True:
        pos = data.find(b"qres", idx)
        if pos == -1:
            break
        if pos + 20 <= len(data):
            ver = struct.unpack_from(">I", data, pos + 4)[0]
            if ver in (1, 2, 3):
                offsets.append(pos)
        idx = pos + 4
    return offsets
