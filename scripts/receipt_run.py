"""Run one command and keep a gzip receipt of it (prt.integrity.run_with_receipt).

Usage: python scripts/receipt_run.py <receipt.json.gz> <timeout_s> -- <command ...>
"""
import sys

sys.path.insert(0, "../../toolkit")
from prt import integrity  # noqa: E402


def main(argv):
    receipt, timeout = argv[0], int(argv[1])
    cmd = argv[3:] if argv[2] == "--" else argv[2:]
    rec = integrity.run_with_receipt(cmd, receipt, timeout=timeout)
    sys.stdout.write(rec["stdout"])
    sys.stderr.write(rec["stderr"][-4000:])
    print(f"receipt {receipt} returncode {rec['returncode']} seconds {rec['seconds']}")
    return 0 if rec["returncode"] == 0 else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
