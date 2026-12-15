#!/usr/bin/env python3
"""CSV assembler for educational VM, variant 17 (48-bit instructions)."""
from __future__ import annotations
import argparse, csv, json, struct, sys
from pathlib import Path

COMMANDS = {
    "LOAD": {"opcode": 24, "fields": (("B", 7), ("C", 29)), "args": 2},
    "READ": {"opcode": 74, "fields": (("B", 7), ("C", 7)), "args": 2},
    "WRITE": {"opcode": 83, "fields": (("B", 7), ("C", 10)), "args": 2},
    "MOD": {"opcode": 10, "fields": (("B", 7), ("C", 13), ("D", 7)), "args": 3},
}

class AssemblyError(ValueError):
    pass

def _check(name: str, value: int, width: int) -> None:
    if not 0 <= value < (1 << width):
        raise AssemblyError(f"{name}={value}: значение не помещается в {width} бит")

def parse_csv(path: str | Path) -> list[dict]:
    program = []
    with open(path, newline="", encoding="utf-8-sig") as f:
        for line_no, row in enumerate(csv.reader(f), 1):
            if not row or not any(cell.strip() for cell in row):
                continue
            if row[0].lstrip().startswith("#"):
                continue
            cells = [x.strip() for x in row]
            if cells[0].upper() in ("COMMAND", "MNEMONIC"):
                continue
            mnemonic = cells[0].upper()
            if mnemonic not in COMMANDS:
                raise AssemblyError(f"строка {line_no}: неизвестная команда {mnemonic!r}")
            spec = COMMANDS[mnemonic]
            if len(cells) != spec["args"] + 1:
                raise AssemblyError(f"строка {line_no}: {mnemonic} ожидает {spec['args']} операнда")
            try:
                values = [int(x, 0) for x in cells[1:]]
            except ValueError as e:
                raise AssemblyError(f"строка {line_no}: операнды должны быть целыми числами") from e
            fields = {"A": spec["opcode"]}
            for (field, width), value in zip(spec["fields"], values):
                _check(field, value, width)
                fields[field] = value
            program.append({"line": line_no, "mnemonic": mnemonic, "fields": fields})
    return program

def encode_instruction(fields: dict) -> bytes:
    value = 0
    offset = 0
    for field, width in (("A", 7), ("B", 7), ("C", 29 if fields["A"] == 24 else 13 if fields["A"] == 10 else 10 if fields["A"] == 83 else 7), ("D", 7)):
        if field in fields:
            _check(field, fields[field], width)
            value |= fields[field] << offset
        offset += width
    if value >= 1 << 48:
        raise AssemblyError("команда превышает 48 бит")
    return value.to_bytes(6, "little")

def assemble(source: str | Path, output: str | Path, test: bool = False) -> list[dict]:
    program = parse_csv(source)
    binary = b"".join(encode_instruction(item["fields"]) for item in program)
    Path(output).write_bytes(binary)
    if test:
        print(json.dumps(program, ensure_ascii=False, indent=2))
        print("Байты:", " ".join(f"{b:02X}" for b in binary))
    print(f"Размер бинарного файла: {len(binary)} байт")
    return program

def main() -> None:
    p = argparse.ArgumentParser(description="Ассемблер УВМ, вариант 17")
    p.add_argument("source", help="CSV-файл программы")
    p.add_argument("output", help="выходной бинарный файл")
    p.add_argument("-t", "--test", action="store_true", help="показать промежуточное представление и байты")
    a = p.parse_args()
    try:
        assemble(a.source, a.output, a.test)
    except (OSError, AssemblyError) as e:
        print(f"Ошибка ассемблера: {e}", file=sys.stderr)
        raise SystemExit(2)

if __name__ == "__main__":
    main()
