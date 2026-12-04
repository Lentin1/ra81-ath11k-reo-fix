#!/usr/bin/env python3
"""Reproduce the verified RA81 REO fix from the exact upstream UBI image."""

import argparse
import hashlib
from pathlib import Path

ORIGINAL_SHA256 = "b21e04d69ec745abe17bba46959d24059bca73271d8b85a97c3f465bb25affdb"
PATCHED_SHA256 = "cad8186e3de235fc385c46cd499492b7bec5d6df3ad8949df6a7ffaf57d9d8d1"
IMAGE_SIZE = 17_694_720

# Physical offsets in this UBI image. The FIT SHA-1 field spans two LEBs.
PATCHES = (
    (0x59D36F, "38", "4e"),  # reo2host-status SPI 312 -> 334
    (0x59D477, "4e", "38"),  # host2tcl-input-ring2 SPI 334 -> 312
    (0x59F1BC, "d4465a41", "d908f283"),  # FIT FDT CRC32
    (0x59F1F0, "e8cbc1851926083c27b39ed547d2", "7e87eb5c0da200cfe79a7736523e"),
    (0x59F1FF, "7325945f5b", "ca1291d8e6"),  # End of FIT FDT SHA-1
)


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def apply_patch(image):
    if len(image) != IMAGE_SIZE or sha256(image) != ORIGINAL_SHA256:
        raise ValueError("Input must match the exact upstream RA81 factory.ubi SHA-256.")

    patched = bytearray(image)
    for offset, original_hex, corrected_hex in PATCHES:
        original = bytes.fromhex(original_hex)
        corrected = bytes.fromhex(corrected_hex)
        end = offset + len(original)
        if patched[offset:end] != original:
            raise ValueError(f"Unexpected bytes at UBI offset 0x{offset:x}.")
        patched[offset:end] = corrected

    if sha256(patched) != PATCHED_SHA256:
        raise ValueError("Patched image SHA-256 mismatch.")
    return patched


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("original", type=Path, help="exact upstream factory.ubi")
    parser.add_argument("output", type=Path, help="output .ubi path, which must not already exist")
    args = parser.parse_args()
    try:
        if args.original.stat().st_size != IMAGE_SIZE:
            raise ValueError(f"Expected a {IMAGE_SIZE}-byte RA81 factory.ubi.")
        patched = apply_patch(args.original.read_bytes())
        with args.output.open("xb") as stream:
            stream.write(patched)
    except (OSError, ValueError) as error:
        parser.exit(1, f"Error: {error}\n")
    print(f"{PATCHED_SHA256}  {args.output}")


if __name__ == "__main__":
    main()
