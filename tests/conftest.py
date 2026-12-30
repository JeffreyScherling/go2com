import signal
import sys
from types import ModuleType

import pytest

from go2com import interpreter, robot


class FakeClock:
    """Simulierte Uhr: sleep() kehrt sofort zurück und stellt nur die Zeit vor."""

    def __init__(self):
        self.now = 0.0
        self.interrupt_at = None  # ab dieser Zeit einmalig ein Signal auslösen
        self.signal = signal.SIGINT  # Strg+C

    def monotonic(self):
        return self.now

    def sleep(self, seconds):
        self.now += seconds
        if self.interrupt_at is not None and self.now >= self.interrupt_at:
            self.interrupt_at = None
            signal.raise_signal(self.signal)


class FakeSportClient:
    """Ersetzt den SportClient des SDK und zeichnet alle Aufrufe auf."""

    def __init__(self):
        self.calls = []
        self.codes = {}  # Befehlsname -> Fehlercode, sonst 0

    def SetTimeout(self, seconds): pass
    def Init(self): pass

    def _record(self, name, *args):
        self.calls.append((name, *args))
        return self.codes.get(name, 0)

    def StandUp(self): return self._record("StandUp")
    def BalanceStand(self): return self._record("BalanceStand")
    def RiseSit(self): return self._record("RiseSit")
    def StandDown(self): return self._record("StandDown")
    def Sit(self): return self._record("Sit")
    def Hello(self): return self._record("Hello")
    def StopMove(self): return self._record("StopMove")
    def Move(self, vx, vy, vyaw): return self._record("Move", vx, vy, vyaw)

    @property
    def names(self):
        return [call[0] for call in self.calls]


@pytest.fixture(autouse=True)
def clock(monkeypatch):
    fake = FakeClock()
    monkeypatch.setattr(interpreter, "time", fake)
    monkeypatch.setattr(robot, "time", fake)
    return fake


@pytest.fixture(autouse=True)
def client(monkeypatch):
    """Falsches SDK; gilt immer, damit Tests nie einen echten Roboter bewegen."""
    fake = FakeSportClient()
    channel = ModuleType("unitree_sdk2py.core.channel")
    channel.ChannelFactoryInitialize = lambda *args: None
    sport = ModuleType("unitree_sdk2py.go2.sport.sport_client")
    sport.SportClient = lambda: fake
    for name in ("unitree_sdk2py", "unitree_sdk2py.core",
                 "unitree_sdk2py.go2", "unitree_sdk2py.go2.sport"):
        monkeypatch.setitem(sys.modules, name, ModuleType(name))
    monkeypatch.setitem(sys.modules, channel.__name__, channel)
    monkeypatch.setitem(sys.modules, sport.__name__, sport)
    return fake


@pytest.fixture(autouse=True)
def restore_signals():
    """main() setzt Signalhandler, die nicht in andere Tests wirken sollen."""
    signals = (signal.SIGTERM, signal.SIGHUP)
    old = [signal.getsignal(s) for s in signals]
    yield
    for s, handler in zip(signals, old):
        signal.signal(s, handler)


@pytest.fixture
def go2(client):
    return robot.Go2Robot("test")
