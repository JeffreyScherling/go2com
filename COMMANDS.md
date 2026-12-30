# Commands

All commands of Go2Com. Commands are not case-sensitive. Speeds, angles and ranges can
have up to two decimal places, written with a point.

## Posture and Gestures

| Command | Go2 command | Effect |
|---|---|---|
| `stand up` | `StandUp()` | stand up |
| `balance stand` | `BalanceStand()` | required before `move` and `turn`, once after `stand up` |
| `sit down` | `Sit()` | sit down |
| `rise sit` | `RiseSit()` | get up from sitting |
| `lay down` | `StandDown()` | lie down |
| `hello` | `Hello()` | greet |
| `stop` | `StopMove()` | stop |

## Movement

| Command | Effect | Default |
|---|---|---|
| `move forward 1 m` | also `backward`, `left`, `right` | distance from `set distance` |
| `turn left 45 deg` | also `right` and `45°` | angle from `set angle` |

## Settings

| Command | Effect | Default |
|---|---|---|
| `set speed 0.25` | walking speed in m/s | 0.3 m/s |
| `set turn speed 30 deg/s` | turning speed | 18 deg/s |
| `set speed slower` | one step slower | -0.1 m/s |
| `set speed faster` | one step faster | +0.1 m/s |
| `set speed step 0.05` | step of `slower` and `faster` | 0.1 m/s |
| `set distance 1 m` | distance for `move` without a value | 1 m |
| `set angle 90 deg` | angle for `turn` without a value | 90 degrees |
| `set range_move 5 m` | maximum distance of a single `move` | 1 m |
| `set range_turn 360 deg` | maximum angle of a single `turn` | 90 degrees |
| `set delay 1 s` | pause after every robot command, at most 10 s | none |

## Speed Levels

| Level | For `move` | Default | For `turn` | Default |
|---|---|---|---|---|
| lower limit | `set min_speed` | 0.1 m/s | `set min_turn` | 6 deg/s |
| slow | `set slow_speed` | 0.2 m/s | `set slow_turn` | 12 deg/s |
| normal | `set normal_speed` | 0.3 m/s | `set normal_turn` | 18 deg/s |
| fast | `set fast_speed` | 0.4 m/s | `set fast_turn` | 24 deg/s |
| upper limit | `set max_speed` | 0.4 m/s | `set max_turn` | 36 deg/s |

Without a value, the level applies from now on. With a value, only the level itself is
changed, e.g. `set slow_speed 0.15` or `set slow_turn 10 deg/s`.

## Flow and Display

| Command | Effect |
|---|---|
| `wait 1 s`, `delay 1 s` | single pause, at most 10 s |
| `repeat 3 { ... }` | repeat, can be nested |
| `show speed` | show the walking speed and its limits |
| `show turn speed` | show the turning speed and its limits |
| `# text` | comment |

## Command Line

| Command | Effect |
|---|---|
| `uv run go2com demo.go2` | dry run in real time |
| `uv run go2com demo.go2 --no-wait` | dry run without waiting times |
| `uv run go2com demo.go2 --interface enp3s0` | run on the real robot |
| `uv run pytest` | run all tests |
| `uv build` | build the package |
