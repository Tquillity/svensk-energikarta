"""Where the scripts read input data (DATA) and write results (OUT). Both can be set with environment variables."""
import os, pathlib
HERE = pathlib.Path(__file__).resolve().parent
DATA = pathlib.Path(os.environ.get('ENERGY_DATA', HERE / 'data'))
OUT = pathlib.Path(os.environ.get('ENERGY_OUT', HERE / 'out'))
OUT.mkdir(parents=True, exist_ok=True)
