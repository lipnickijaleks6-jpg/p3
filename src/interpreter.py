#!/usr/bin/env python3
"""Interpreter for educational VM, variant 17."""
from __future__ import annotations
import argparse, json, sys
from pathlib import Path

INSTRUCTION_SIZE = 6
REGISTER_COUNT = 128
DATA_SIZE = 1 << 10

def decode(raw: bytes) -> dict:
    if len(raw) != INSTRUCTION_SIZE:
        raise ValueError("неполная команда: требуется 6 байт")
    word = int.from_bytes(raw, "little")
    opcode = word & 0x7F
    if opcode == 24:
        return {"A": opcode, "B": (word >> 7) & 0x7F, "C": (word >> 14) & ((1 << 29) - 1)}
    if opcode in (74, 83):
        cw = 7 if opcode == 74 else 10
        return {"A": opcode, "B": (word >> 7) & 0x7F, "C": (word >> 14) & ((1 << cw) - 1)}
    if opcode == 10:
        return {"A": opcode, "B": (word >> 7) & 0x7F, "C": (word >> 14) & 0x1FFF, "D": (word >> 27) & 0x7F}
    raise ValueError(f"неизвестный код операции: {opcode}")

def execute(binary: bytes, data: list[int] | None = None, max_steps: int = 100000) -> tuple[list[int], list[int], int]:
    if len(binary) % INSTRUCTION_SIZE:
        raise ValueError("размер программы должен быть кратен 6 байтам")
    code = [binary[i:i+INSTRUCTION_SIZE] for i in range(0, len(binary), INSTRUCTION_SIZE)]
    memory = list(data) if data is not None else [0] * DATA_SIZE
    if len(memory) < DATA_SIZE:
        memory.extend([0] * (DATA_SIZE - len(memory)))
    registers = [0] * REGISTER_COUNT
    pc = 0
    steps = 0
    while pc < len(code):
        if steps >= max_steps:
            raise RuntimeError("превышен лимит команд")
        ins = decode(code[pc]); op = ins["A"]
        b, c = ins["B"], ins["C"]
        if op == 24:
            registers[b] = c
        elif op == 74:
            address = registers[b]
            if not 0 <= address < len(memory): raise IndexError(f"READ: адрес {address} вне памяти")
            registers[c] = memory[address]
        elif op == 83:
            if not 0 <= c < len(memory): raise IndexError(f"WRITE: адрес {c} вне памяти")
            memory[c] = registers[b]
        elif op == 10:
            address = registers[b] + c
            if not 0 <= address < len(memory): raise IndexError(f"MOD: адрес {address} вне памяти")
            divisor = memory[address]
            if divisor == 0: raise ZeroDivisionError(f"MOD: деление на ноль по адресу {address}")
            d = ins["D"]
            registers[d] %= divisor
        pc += 1; steps += 1
    return registers, memory, steps

def dump_memory(memory: list[int], path: str | Path, start: int, end: int) -> None:
    if start < 0 or end < start or end >= len(memory):
        raise ValueError(f"неверный диапазон дампа {start}..{end}; память содержит {len(memory)} ячеек")
    payload = {str(i): memory[i] for i in range(start, end + 1)}
    Path(path).write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

def main() -> None:
    p = argparse.ArgumentParser(description="Интерпретатор УВМ, вариант 17")
    p.add_argument("binary", help="бинарная программа")
    p.add_argument("dump", help="JSON-файл дампа памяти")
    p.add_argument("start", type=int, help="начальный адрес дампа")
    p.add_argument("end", type=int, help="конечный адрес дампа включительно")
    p.add_argument("--data", help="JSON-файл начального содержимого памяти (массив или объект адрес:значение)")
    a = p.parse_args()
    try:
        initial = None
        if a.data:
            obj = json.loads(Path(a.data).read_text(encoding="utf-8"))
            if isinstance(obj, list): initial = obj
            elif isinstance(obj, dict):
                initial = [0] * DATA_SIZE
                for k, v in obj.items(): initial[int(k)] = int(v)
            else: raise ValueError("начальная память должна быть JSON-массивом или объектом")
        regs, memory, steps = execute(Path(a.binary).read_bytes(), initial)
        dump_memory(memory, a.dump, a.start, a.end)
        print(f"Выполнено команд: {steps}")
        print(f"Дамп памяти: {a.dump} (адреса {a.start}..{a.end})")
    except (OSError, ValueError, IndexError, RuntimeError, ZeroDivisionError) as e:
        print(f"Ошибка интерпретатора: {e}", file=sys.stderr)
        raise SystemExit(2)

if __name__ == "__main__": main()
