"""Entrada da distribuição local do Windows."""

import multiprocessing

if __name__ == "__main__":
    multiprocessing.freeze_support()
    from infra.server import main

    main()
