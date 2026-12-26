# cn-uscc-check

Check the last character of one saved 18-character unified social credit identifier.

[![Checks](https://github.com/bde-labs/cn-uscc-check/actions/workflows/checks.yml/badge.svg)](https://github.com/bde-labs/cn-uscc-check/actions/workflows/checks.yml)
![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-blue)
![Zero dependencies](https://img.shields.io/badge/dependencies-0-brightgreen)
![License: MIT](https://img.shields.io/badge/license-MIT-green)

## Quickstart

```sh
uvx --from git+https://github.com/bde-labs/cn-uscc-check cn-uscc-check samples/clean.txt
pipx install git+https://github.com/bde-labs/cn-uscc-check
python3 -B -m cn_uscc_check samples/clean.txt
```

```text
$ cn-uscc-check samples/clean.txt
cn-uscc-check 91350100M000100Y43
$ cn-uscc-check samples/bad-check.txt
error bad-check
```

## What it checks

The file holds one code of 18 characters from the GB 32100-2015 Appendix A alphabet: digits 0-9 and A, B, C, D, E, F, G, H, J, K, L, M, N, P, Q, R, T, U, W, X, Y. The first 17 characters are multiplied by the Table 4 weights 1, 3, 9, 27, 19, 26, 16, 17, 20, 29, 25, 13, 8, 24, 10, 30, and 28. Those weights are 3 to the power of the position, counting from 0, modulo 31. The check character is the Appendix A character for `(31 - (sum mod 31)) mod 31`. Remainder 0 is the character 0. Remainder 1 is Y.

Appendix B works the body `91350100M000100Y4`. M is 21 and Y is 30. The products sum to 1640, and 1640 modulo 31 is 28, so the last character is 3. `91350100M000100Y43` passes. The same body ending in 4 fails. Seventeen zeros also pass, because a remainder of 0 is the character 0. The body `00000000000000039` has remainder 1, so it passes only when it ends in Y.

## Scope and non-goals

The tool reads one saved file. It checks the alphabet and the check character. It does not look up a register. It does not check department codes, category codes, region codes, or the subject-code layout. Lowercase letters, spaces, and hyphens are rejected. A file longer than 64 raw bytes is rejected before those checks.

## Contributing

Issues, extra fixtures, and pull requests are welcome. Keep the tool offline, standard-library only, and covered by `bash check`.
