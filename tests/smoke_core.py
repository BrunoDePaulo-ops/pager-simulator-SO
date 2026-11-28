"""Smoke test manual do core. Rode: python3 tests/smoke_core.py"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.core.memory import Memory
from src.core.page import Page
from src.core.metrics import Metrics


def main():
    m = Memory(3)
    print("memória vazia:", m)
    assert m.find_free_frame().id == 0
    assert not m.is_full()

    p7 = Page(id=7)
    p7.reset_for_load(0)
    m.frames[0].load(p7)
    print("após carregar 7:", m)

    assert m.find_free_frame().id == 1
    assert m.find_page(7).id == 0
    assert m.find_page(99) is None

    met = Metrics()
    met.register_ref()
    met.register_fault()
    met.register_eviction(p7)
    assert met.evictions == 1
    assert met.disk_writes == 0          # p7.M == False
    p7.M = True
    met.register_eviction(p7)
    assert met.disk_writes == 1          # agora conta escrita

    print("fault_rate:", met.fault_rate)
    print("OK — Bloco 1 funcionando")


if __name__ == "__main__":
    main()