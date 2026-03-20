import os
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
os.chdir(BASE_DIR)
sys.path.insert(0, str(BASE_DIR))

os.environ.setdefault('SCHEDULER_ENABLED', '1')

from app import app

if __name__ == '__main__':
    host = os.environ.get('PATENT_HOST', '0.0.0.0')
    port = int(os.environ.get('PATENT_PORT', '1028'))
    app.run(host=host, port=port, debug=False)
