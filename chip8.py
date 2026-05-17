import random


FONTSET = [
    0xF0, 0x90, 0x90, 0x90, 0xF0,
    0x20, 0x60, 0x20, 0x20, 0x70,
    0xF0, 0x10, 0xF0, 0x80, 0xF0,
    0xF0, 0x10, 0xF0, 0x10, 0xF0,
    0x90, 0x90, 0xF0, 0x10, 0x10,
    0xF0, 0x80, 0xF0, 0x10, 0xF0,
    0xF0, 0x80, 0xF0, 0x90, 0xF0,
    0xF0, 0x10, 0x20, 0x40, 0x40,
    0xF0, 0x90, 0xF0, 0x90, 0xF0,
    0xF0, 0x90, 0xF0, 0x10, 0xF0,
    0xF0, 0x90, 0xF0, 0x90, 0x90,
    0xE0, 0x90, 0xE0, 0x90, 0xE0,
    0xF0, 0x80, 0x80, 0x80, 0xF0,
    0xE0, 0x90, 0x90, 0x90, 0xE0,
    0xF0, 0x80, 0xF0, 0x80, 0xF0,
    0xF0, 0x80, 0xF0, 0x80, 0x80,
]


class Chip8:
    def __init__(self):
        self.memory = [0] * 4096
        # load fontset at 0x50
        for i, b in enumerate(FONTSET):
            self.memory[0x50 + i] = b

        self.V = [0] * 16
        self.I = 0
        self.pc = 0x200
        self.stack = []
        self.sp = 0
        self.gfx = [0] * (64 * 32)
        self.delay_timer = 0
        self.sound_timer = 0
        self.key = [0] * 16
        self.draw_flag = False

        self.opcode = 0

        # waiting for keypress (Fx0A)
        self.waiting_for_key = False
        self.waiting_register = None

    def load_rom(self, path):
        with open(path, 'rb') as f:
            rom = f.read()
        for i, b in enumerate(rom):
            self.memory[0x200 + i] = b

    def set_key(self, idx, value):
        self.key[idx] = 1 if value else 0
        if self.waiting_for_key and value:
            self.V[self.waiting_register] = idx
            self.waiting_for_key = False
            self.waiting_register = None

    def cycle(self):
        if self.waiting_for_key:
            # don't fetch/execute while waiting
            return

        self.opcode = self.memory[self.pc] << 8 | self.memory[self.pc + 1]
        nnn = self.opcode & 0x0FFF
        n = self.opcode & 0x000F
        x = (self.opcode & 0x0F00) >> 8
        y = (self.opcode & 0x00F0) >> 4
        kk = self.opcode & 0x00FF

        advance_pc = True

        if self.opcode == 0x00E0:
            # Clear screen
            self.gfx = [0] * (64 * 32)
            self.draw_flag = True
        elif self.opcode == 0x00EE:
            # Return from subroutine
            self.pc = self.stack.pop()
        elif (self.opcode & 0xF000) == 0x1000:
            self.pc = nnn
            advance_pc = False
        elif (self.opcode & 0xF000) == 0x2000:
            self.stack.append(self.pc + 2)
            self.pc = nnn
            advance_pc = False
        elif (self.opcode & 0xF000) == 0x3000:
            if self.V[x] == kk:
                self.pc += 2
        elif (self.opcode & 0xF000) == 0x4000:
            if self.V[x] != kk:
                self.pc += 2
        elif (self.opcode & 0xF00F) == 0x5000:
            if self.V[x] == self.V[y]:
                self.pc += 2
        elif (self.opcode & 0xF000) == 0x6000:
            self.V[x] = kk
        elif (self.opcode & 0xF000) == 0x7000:
            self.V[x] = (self.V[x] + kk) & 0xFF
        elif (self.opcode & 0xF00F) == 0x8000:
            self.V[x] = self.V[y]
        elif (self.opcode & 0xF00F) == 0x8001:
            self.V[x] |= self.V[y]
        elif (self.opcode & 0xF00F) == 0x8002:
            self.V[x] &= self.V[y]
        elif (self.opcode & 0xF00F) == 0x8003:
            self.V[x] ^= self.V[y]
        elif (self.opcode & 0xF00F) == 0x8004:
            res = self.V[x] + self.V[y]
            self.V[0xF] = 1 if res > 0xFF else 0
            self.V[x] = res & 0xFF
        elif (self.opcode & 0xF00F) == 0x8005:
            self.V[0xF] = 1 if self.V[x] > self.V[y] else 0
            self.V[x] = (self.V[x] - self.V[y]) & 0xFF
        elif (self.opcode & 0xF00F) == 0x8006:
            self.V[0xF] = self.V[x] & 0x1
            self.V[x] >>= 1
        elif (self.opcode & 0xF00F) == 0x8007:
            self.V[0xF] = 1 if self.V[y] > self.V[x] else 0
            self.V[x] = (self.V[y] - self.V[x]) & 0xFF
        elif (self.opcode & 0xF00F) == 0x800E:
            self.V[0xF] = (self.V[x] >> 7) & 1
            self.V[x] = (self.V[x] << 1) & 0xFF
        elif (self.opcode & 0xF00F) == 0x9000:
            if self.V[x] != self.V[y]:
                self.pc += 2
        elif (self.opcode & 0xF000) == 0xA000:
            self.I = nnn
        elif (self.opcode & 0xF000) == 0xB000:
            self.pc = (nnn + self.V[0]) & 0xFFF
            advance_pc = False
        elif (self.opcode & 0xF000) == 0xC000:
            self.V[x] = random.randint(0, 255) & kk
        elif (self.opcode & 0xF000) == 0xD000:
            vx = self.V[x] % 64
            vy = self.V[y] % 32
            height = n
            self.V[0xF] = 0
            for row in range(height):
                sprite = self.memory[self.I + row]
                for col in range(8):
                    if (sprite & (0x80 >> col)) != 0:
                        px = (vx + col) % 64
                        py = (vy + row) % 32
                        idx = px + (py * 64)
                        if self.gfx[idx] == 1:
                            self.V[0xF] = 1
                        self.gfx[idx] ^= 1
            self.draw_flag = True
        elif (self.opcode & 0xF0FF) == 0xE09E:
            if self.key[self.V[x]]:
                self.pc += 2
        elif (self.opcode & 0xF0FF) == 0xE0A1:
            if not self.key[self.V[x]]:
                self.pc += 2
        elif (self.opcode & 0xF0FF) == 0xF007:
            self.V[x] = self.delay_timer
        elif (self.opcode & 0xF0FF) == 0xF00A:
            # wait for key press, store in Vx
            self.waiting_for_key = True
            self.waiting_register = x
            advance_pc = False
        elif (self.opcode & 0xF0FF) == 0xF015:
            self.delay_timer = self.V[x]
        elif (self.opcode & 0xF0FF) == 0xF018:
            self.sound_timer = self.V[x]
        elif (self.opcode & 0xF0FF) == 0xF01E:
            self.I = (self.I + self.V[x]) & 0xFFF
        elif (self.opcode & 0xF0FF) == 0xF029:
            # set I to location of sprite for digit Vx
            digit = self.V[x]
            self.I = 0x50 + (digit * 5)
        elif (self.opcode & 0xF0FF) == 0xF033:
            # BCD
            val = self.V[x]
            self.memory[self.I] = val // 100
            self.memory[self.I + 1] = (val // 10) % 10
            self.memory[self.I + 2] = val % 10
        elif (self.opcode & 0xF0FF) == 0xF055:
            for i in range(x + 1):
                self.memory[self.I + i] = self.V[i]
        elif (self.opcode & 0xF0FF) == 0xF065:
            for i in range(x + 1):
                self.V[i] = self.memory[self.I + i]
        else:
            # Unknown opcode; ignore
            pass

        if advance_pc:
            self.pc = (self.pc + 2) & 0xFFF

    def tick_timers(self):
        if self.delay_timer > 0:
            self.delay_timer -= 1
        if self.sound_timer > 0:
            self.sound_timer -= 1
