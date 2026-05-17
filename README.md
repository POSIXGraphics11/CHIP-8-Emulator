# CHIP-8 Emulator

Simple CHIP-8 emulator implemented in Python using `pygame` for display and input.

Usage
------

Install dependencies:

```bash
pip install -r requirements.txt
```

Run with a ROM file:

```bash
python3 main.py path/to/game.ch8
```

Controls
--------

The keyboard layout maps to the CHIP-8 keypad as follows:

```
1 2 3 4     -> 1 2 3 C
Q W E R     -> 4 5 6 D
A S D F     -> 7 8 9 E
Z X C V     -> A 0 B F
```

Files
-----

- `chip8.py`: emulator core
- `main.py`: pygame frontend and runner
- `requirements.txt`: dependencies

Notes
-----

This is a minimal but functional CHIP-8 implementation. If you'd like features (save states, debugger, higher accuracy timers), tell me which next.
