"""Entry point: ./olp <command> (or python3 -I olp_cli.py <command>). Puts the repo root on sys.path explicitly,
because -I (isolated mode) does not, and runs olp.__main__."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from olp.__main__ import main
sys.exit(main(sys.argv[1:]))
