import json, sys, tempfile, unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from assembler import parse_csv, encode_instruction, assemble
from interpreter import decode, execute

class Variant17Tests(unittest.TestCase):
    def test_specification_encodings(self):
        samples = [
            ({"A":24,"B":37,"C":893}, bytes.fromhex("98 52 DF 00 00 00")),
            ({"A":74,"B":13,"C":125}, bytes.fromhex("CA 46 1F 00 00 00")),
            ({"A":83,"B":40,"C":305}, bytes.fromhex("53 54 4C 00 00 00")),
            ({"A":10,"B":56,"C":974,"D":106}, bytes.fromhex("0A 9C F3 50 03 00")),
        ]
        for fields, expected in samples:
            self.assertEqual(encode_instruction(fields), expected)
            self.assertEqual(decode(expected), fields)

    def test_vector_modulo_examples(self):
        binary_path = Path(tempfile.mktemp())
        assemble(ROOT / "programs/vector_modulo.csv", binary_path)
        for name in ("vector_example_1.json", "vector_example_2.json", "vector_example_3.json"):
            initial = json.loads((ROOT / "programs" / name).read_text())
            _, memory, steps = execute(binary_path.read_bytes(), [initial.get(str(i), 0) for i in range(1024)])
            self.assertEqual(memory[200], 204)
            for i in range(100, 108):
                self.assertEqual(memory[i], initial[str(i)] % 204)
            self.assertEqual(steps, 40)
        binary_path.unlink()

    def test_copy_array(self):
        binary_path = Path(tempfile.mktemp())
        assemble(ROOT / "programs/copy_array.csv", binary_path)
        initial = [0] * 1024
        initial[300:304] = [11, 22, 33, 44]
        _, memory, _ = execute(binary_path.read_bytes(), initial)
        self.assertEqual(memory[400:404], [11, 22, 33, 44])
        binary_path.unlink()

if __name__ == "__main__": unittest.main()
