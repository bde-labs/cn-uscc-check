import os
import random
import subprocess
import sys
import unittest

from cn_uscc_check.cli import (
    ALPHABET,
    OPEN_FLAGS,
    USAGE,
    VALUE,
    WEIGHTS,
    evaluate,
    expected_value,
)

CLEAN = b"91350100M000100Y43"
BAD = b"91350100M000100Y44"
ZERO = b"000000000000000000"
SCOUT_Y = b"00000000000000039Y"
SCOUT_BAD = b"000000000000000390"
KNOWN_ERRORS = (
    "error too-large\n",
    "error bad-char\n",
    "error bad-length\n",
    "error bad-check\n",
)


def run_cli(args, columns="80"):
    env = os.environ.copy()
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["COLUMNS"] = columns
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    return subprocess.run(
        [sys.executable, "-B", *args],
        cwd=root,
        env=env,
        capture_output=True,
    )


class Tests(unittest.TestCase):
    def test_help_short(self):
        result = run_cli(["-m", "cn_uscc_check", "-h"])
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout, USAGE.encode())
        self.assertEqual(result.stderr, b"")

    def test_help_long(self):
        result = run_cli(["-m", "cn_uscc_check.cli", "--help"])
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout, USAGE.encode())
        self.assertEqual(result.stderr, b"")

    def test_help_is_stdout(self):
        self.assertTrue(USAGE.endswith("\n"))
        self.assertEqual(USAGE.count("\n"), 1)

    def test_no_args_usage(self):
        result = run_cli(["-m", "cn_uscc_check"])
        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stdout, b"")
        self.assertEqual(result.stderr, USAGE.encode())

    def test_two_args_usage(self):
        result = run_cli(
            ["-m", "cn_uscc_check", "samples/clean.txt", "samples/bad-check.txt"]
        )
        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stderr, USAGE.encode())
        self.assertEqual(result.stdout, b"")

    def test_unknown_flag_usage(self):
        result = run_cli(["-m", "cn_uscc_check", "--json"])
        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stderr, USAGE.encode())
        self.assertNotIn(b"--json", result.stderr)

    def test_newline_in_flag_stays_one_usage_line(self):
        result = run_cli(["-m", "cn_uscc_check", "-h\nextra"])
        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stderr, USAGE.encode())
        self.assertEqual(result.stderr.count(b"\n"), 1)
        self.assertNotIn(b"extra", result.stderr)

    def test_dash_filename_is_not_usage(self):
        result = run_cli(["-m", "cn_uscc_check", "-"])
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout, b"error unreadable\n")
        self.assertEqual(result.stderr, b"")

    def test_usage_ignores_columns(self):
        narrow = run_cli(["-m", "cn_uscc_check"], "20")
        wide = run_cli(["-m", "cn_uscc_check"], "200")
        self.assertEqual(narrow.stderr, wide.stderr)
        self.assertEqual(narrow.stderr, USAGE.encode())

    def test_missing_file_unreadable(self):
        result = run_cli(["-m", "cn_uscc_check", "samples/missing-file"])
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout, b"error unreadable\n")
        self.assertNotIn(b"missing-file", result.stdout)

    def test_directory_unreadable(self):
        result = run_cli(["-m", "cn_uscc_check", "samples"])
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout, b"error unreadable\n")

    def test_open_uses_no_follow(self):
        self.assertTrue(OPEN_FLAGS & os.O_NOFOLLOW)
        self.assertTrue(OPEN_FLAGS & os.O_NONBLOCK)
        self.assertEqual(OPEN_FLAGS & os.O_ACCMODE, os.O_RDONLY)

    def test_fifo_is_unreadable(self):
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            fifo = os.path.join(tmp, "pipe")
            os.mkfifo(fifo)
            env = os.environ.copy()
            env["PYTHONDONTWRITEBYTECODE"] = "1"
            env["COLUMNS"] = "80"
            root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            try:
                result = subprocess.run(
                    [sys.executable, "-B", "-m", "cn_uscc_check", fifo],
                    cwd=root,
                    env=env,
                    capture_output=True,
                    timeout=2,
                )
            except subprocess.TimeoutExpired:
                self.fail("fifo open blocked")
            self.assertEqual(result.returncode, 1)
            self.assertEqual(result.stdout, b"error unreadable\n")
            self.assertEqual(result.stderr, b"")

    def test_too_large_65(self):
        self.assertEqual(evaluate(b"A" * 65), (1, "error too-large\n"))

    def test_exact_64_is_not_too_large(self):
        self.assertEqual(evaluate(b"0" * 64), (1, "error bad-length\n"))

    def test_too_large_before_bad_char(self):
        self.assertEqual(evaluate(b"!" * 65)[1], "error too-large\n")

    def test_lowercase_bad_char(self):
        self.assertEqual(evaluate(b"91350100m000100y43")[1], "error bad-char\n")

    def test_excluded_letters_bad_char(self):
        for letter in b"IOSVZ":
            body = bytearray(CLEAN)
            body[0] = letter
            self.assertEqual(evaluate(bytes(body))[1], "error bad-char\n")

    def test_hyphen_bad_char(self):
        self.assertEqual(evaluate(b"91350100-000100Y43")[1], "error bad-char\n")

    def test_space_bad_char(self):
        self.assertEqual(evaluate(b"91350100 000100Y43")[1], "error bad-char\n")

    def test_cr_bad_char(self):
        self.assertEqual(evaluate(CLEAN + b"\r\n")[1], "error bad-char\n")

    def test_nul_bad_char(self):
        self.assertEqual(evaluate(b"\x00" * 18)[1], "error bad-char\n")

    def test_non_ascii_digit_bad_char(self):
        raw = "９".encode() + b"0" * 17
        self.assertEqual(evaluate(raw)[1], "error bad-char\n")

    def test_check_char_outside_alphabet_is_bad_char(self):
        self.assertEqual(evaluate(CLEAN[:17] + b"I")[1], "error bad-char\n")

    def test_empty_bad_length(self):
        self.assertEqual(evaluate(b"")[1], "error bad-length\n")

    def test_lone_lf_bad_length(self):
        self.assertEqual(evaluate(b"\n")[1], "error bad-length\n")

    def test_seventeen_bad_length(self):
        self.assertEqual(evaluate(CLEAN[:17])[1], "error bad-length\n")

    def test_nineteen_bad_length(self):
        self.assertEqual(evaluate(CLEAN + b"0")[1], "error bad-length\n")

    def test_one_char_bad_length(self):
        self.assertEqual(evaluate(b"0")[1], "error bad-length\n")

    def test_appendix_b_passes(self):
        self.assertEqual(
            evaluate(CLEAN + b"\n"),
            (0, "cn-uscc-check 91350100M000100Y43\n"),
        )

    def test_appendix_b_wrong_check(self):
        self.assertEqual(evaluate(BAD), (1, "error bad-check\n"))

    def test_seventeen_zeros_pass(self):
        self.assertEqual(
            evaluate(ZERO),
            (0, "cn-uscc-check 000000000000000000\n"),
        )

    def test_remainder_one_scout_body(self):
        self.assertEqual(
            evaluate(SCOUT_Y),
            (0, "cn-uscc-check 00000000000000039Y\n"),
        )

    def test_remainder_one_scout_wrong_ending(self):
        self.assertEqual(evaluate(SCOUT_BAD), (1, "error bad-check\n"))

    def test_each_remainder_0_through_30(self):
        seen = []
        for remainder in range(31):
            body = bytes([ALPHABET[remainder]]) + b"0" * 16
            total = sum(VALUE[byte] * WEIGHTS[i] for i, byte in enumerate(body))
            self.assertEqual(total % 31, remainder)
            check = ALPHABET[expected_value(body)]
            code = body + bytes([check])
            self.assertEqual(
                evaluate(code),
                (0, "cn-uscc-check " + code.decode("ascii") + "\n"),
            )
            wrong = ALPHABET[(VALUE[check] + 1) % 31]
            self.assertEqual(evaluate(body + bytes([wrong]))[1], "error bad-check\n")
            seen.append(remainder)
        self.assertEqual(seen, list(range(31)))

    def test_value_18_is_j(self):
        self.assertEqual(ALPHABET[18:19], b"J")
        self.assertEqual(CLEAN[-1:], b"3")
        self.assertNotEqual(ALPHABET[18:19], CLEAN[-1:])

    def test_weights_match_powers(self):
        power = 1
        got = []
        for _ in range(17):
            got.append(power)
            power = (power * 3) % 31
        self.assertEqual(tuple(got), WEIGHTS)

    def test_appendix_products(self):
        values = [VALUE[byte] for byte in CLEAN[:17]]
        products = [values[i] * WEIGHTS[i] for i in range(17)]
        self.assertEqual(
            values,
            [9, 1, 3, 5, 0, 1, 0, 0, 21, 0, 0, 0, 1, 0, 0, 30, 4],
        )
        self.assertEqual(
            products,
            [9, 3, 27, 135, 0, 26, 0, 0, 420, 0, 0, 0, 8, 0, 0, 900, 112],
        )
        self.assertEqual(sum(products), 1640)
        self.assertEqual(1640 % 31, 28)
        self.assertEqual(expected_value(CLEAN[:17]), 3)

    def test_module_main(self):
        result = run_cli(["-m", "cn_uscc_check", "samples/clean.txt"])
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout, b"cn-uscc-check 91350100M000100Y43\n")

    def test_module_cli(self):
        result = run_cli(["-m", "cn_uscc_check.cli", "samples/bad-check.txt"])
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout, b"error bad-check\n")

    def test_console_entry_calls_main_without_argv(self):
        code = (
            "import cn_uscc_check.cli as cli; raise SystemExit(cli.main())"
        )
        good = run_cli(["-c", code, "samples/clean.txt"])
        self.assertEqual(good.returncode, 0)
        self.assertEqual(good.stdout, b"cn-uscc-check 91350100M000100Y43\n")
        self.assertEqual(good.stderr, b"")
        bad = run_cli(["-c", code, "samples/bad-check.txt"])
        self.assertEqual(bad.returncode, 1)
        self.assertEqual(bad.stdout, b"error bad-check\n")
        self.assertEqual(bad.stderr, b"")

    def test_sample_clean_subprocess(self):
        result = run_cli(["-m", "cn_uscc_check", "samples/clean.txt"])
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout, b"cn-uscc-check 91350100M000100Y43\n")

    def test_sample_bad_subprocess(self):
        result = run_cli(["-m", "cn_uscc_check", "samples/bad-check.txt"])
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout, b"error bad-check\n")
        self.assertEqual(result.stderr, b"")

    def test_success_does_not_add_separators(self):
        line = evaluate(CLEAN)[1]
        code = line.split(" ", 1)[1]
        self.assertEqual(code, "91350100M000100Y43\n")
        self.assertNotIn(" ", code)
        self.assertNotIn("-", code)

    def test_crlf_is_bad_char(self):
        self.assertEqual(evaluate(CLEAN + b"\r\n")[1], "error bad-char\n")

    def test_two_lfs_bad_char(self):
        self.assertEqual(evaluate(CLEAN + b"\n\n")[1], "error bad-char\n")

    def test_no_input_echo(self):
        code, line = evaluate(b"Z" * 18)
        self.assertEqual(code, 1)
        self.assertEqual(line, "error bad-char\n")
        self.assertNotIn("Z", line)

    def test_fuzz_short_random(self):
        rng = random.Random(20261209)
        for _ in range(200):
            raw = bytes(rng.randrange(256) for _ in range(rng.randrange(0, 66)))
            code, line = evaluate(raw)
            self.assertIn(code, (0, 1))
            self.assertEqual(line.count("\n"), 1)
            if code == 0:
                self.assertTrue(line.startswith("cn-uscc-check "))
            else:
                self.assertIn(line, KNOWN_ERRORS)
        for _ in range(50):
            body = bytes(ALPHABET[rng.randrange(31)] for _ in range(17))
            good = body + bytes([ALPHABET[expected_value(body)]])
            self.assertEqual(evaluate(good)[0], 0)
            flipped = bytearray(good)
            index = rng.randrange(18)
            flipped[index] = ALPHABET[(VALUE[flipped[index]] + 1) % 31]
            code, line = evaluate(bytes(flipped))
            self.assertIn(code, (0, 1))
            self.assertEqual(line.count("\n"), 1)


if __name__ == "__main__":
    unittest.main()
