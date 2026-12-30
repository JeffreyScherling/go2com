import time


class RobotError(Exception):
    """Der Roboter hat einen Befehl nicht ausgeführt."""


class DryRunRobot:
    """Gibt nur aus, was der echte Roboter tun würde."""

    def __init__(self):
        self._last_move = None

    def _log(self, text):
        print(text)
        self._last_move = None

    def stand_up(self): self._log("StandUp")
    def balance_stand(self): self._log("BalanceStand")
    def rise_sit(self): self._log("RiseSit")
    def lay_down(self): self._log("StandDown")
    def sit_down(self): self._log("Sit")
    def hello(self): self._log("Hello")
    def stop(self): self._log("StopMove")

    def move(self, vx, vy, vyaw):
        if (vx, vy, vyaw) != self._last_move:  # nachgesendete Moves nur einmal zeigen
            print(f"Move({vx}, {vy}, {vyaw})")
            self._last_move = (vx, vy, vyaw)


class Go2Robot:
    """Echter Go2 über unitree_sdk2_python."""

    def __init__(self, interface):
        from unitree_sdk2py.core.channel import ChannelFactoryInitialize
        from unitree_sdk2py.go2.sport.sport_client import SportClient

        try:
            ChannelFactoryInitialize(0, interface)
        except Exception as e:  # das SDK wirft hier nur eine allgemeine Exception
            raise RobotError(f"Keine Verbindung über {interface}: {e}") from e
        self.client = SportClient()
        self.client.SetTimeout(10.0)
        self.client.Init()

    def _call(self, name, *args):
        code = getattr(self.client, name)(*args)
        if code != 0:
            raise RobotError(f"{name} fehlgeschlagen (Code {code})")

    def stand_up(self):
        self._call("StandUp")
        time.sleep(2)

    def balance_stand(self):
        self._call("BalanceStand")
        time.sleep(1)

    def rise_sit(self):
        self._call("RiseSit")
        time.sleep(2)

    def lay_down(self):
        self._call("StandDown")
        time.sleep(2)

    def sit_down(self):
        self._call("Sit")
        time.sleep(2)

    def hello(self):
        self._call("Hello")
        time.sleep(3)

    def stop(self):
        self._call("StopMove")

    def move(self, vx, vy, vyaw):
        self._call("Move", vx, vy, vyaw)
