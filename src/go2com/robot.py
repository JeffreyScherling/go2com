import time


class DryRunRobot:
    """Gibt nur aus, was der echte Roboter tun würde."""

    def __init__(self):
        self._last = None

    def _log(self, text):
        if text != self._last:  # wiederholte Move-Aufrufe nur einmal zeigen
            print(text)
            self._last = text

    def stand_up(self): self._log("StandUp")
    def balance_stand(self): self._log("BalanceStand")
    def rise_sit(self): self._log("RiseSit")
    def lay_down(self): self._log("StandDown")
    def sit_down(self): self._log("Sit")
    def hello(self): self._log("Hello")
    def stop(self): self._log("StopMove")
    def move(self, vx, vy, vyaw): self._log(f"Move({vx}, {vy}, {vyaw})")


class Go2Robot:
    """Echter Go2 über unitree_sdk2_python."""

    def __init__(self, interface):
        from unitree_sdk2py.core.channel import ChannelFactoryInitialize
        from unitree_sdk2py.go2.sport.sport_client import SportClient

        ChannelFactoryInitialize(0, interface)
        self.client = SportClient()
        self.client.SetTimeout(10.0)
        self.client.Init()

    def stand_up(self):
        self.client.StandUp()
        time.sleep(2)

    def balance_stand(self):
        self.client.BalanceStand()
        time.sleep(1)

    def rise_sit(self):
        self.client.RiseSit()
        time.sleep(2)

    def lay_down(self):
        self.client.StandDown()
        time.sleep(2)

    def sit_down(self):
        self.client.Sit()
        time.sleep(2)

    def hello(self):
        self.client.Hello()
        time.sleep(3)

    def stop(self):
        self.client.StopMove()

    def move(self, vx, vy, vyaw):
        self.client.Move(vx, vy, vyaw)
