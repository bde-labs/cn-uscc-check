import os
import stat
import sys

ALPHABET = b"0123456789ABCDEFGHJKLMNPQRTUWXY"
VALUE = {byte: index for index, byte in enumerate(ALPHABET)}
WEIGHTS = (1, 3, 9, 27, 19, 26, 16, 17, 20, 29, 25, 13, 8, 24, 10, 30, 28)
USAGE = "usage: cn-uscc-check FILE\n"
READ_CAP = 64
OPEN_FLAGS = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK


def expected_value(body):
    total = 0
    for index, byte in enumerate(body):
        total += VALUE[byte] * WEIGHTS[index]
    return (31 - (total % 31)) % 31


def evaluate(raw):
    if len(raw) > READ_CAP:
        return 1, "error too-large\n"
    data = raw[:-1] if raw.endswith(b"\n") else raw
    for byte in data:
        if byte not in VALUE:
            return 1, "error bad-char\n"
    if len(data) != 18:
        return 1, "error bad-length\n"
    if VALUE[data[17]] != expected_value(data[:17]):
        return 1, "error bad-check\n"
    return 0, "cn-uscc-check " + data.decode("ascii") + "\n"


def finish(code, line):
    sys.stdout.write(line)
    return code


def main(argv=None):
    if argv is None:
        argv = sys.argv
    if len(argv) == 2 and argv[1] in ("-h", "--help"):
        return finish(0, USAGE)
    if len(argv) != 2 or (argv[1].startswith("-") and argv[1] != "-"):
        sys.stderr.write(USAGE)
        return 2
    try:
        fd = os.open(argv[1], OPEN_FLAGS)
    except OSError:
        return finish(1, "error unreadable\n")
    try:
        try:
            info = os.fstat(fd)
            if not stat.S_ISREG(info.st_mode):
                return finish(1, "error unreadable\n")
            raw = os.read(fd, READ_CAP + 1)
        except OSError:
            return finish(1, "error unreadable\n")
    finally:
        os.close(fd)
    code, line = evaluate(raw)
    return finish(code, line)


if __name__ == "__main__":
    sys.exit(main(sys.argv))
