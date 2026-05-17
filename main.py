import sys
import time
import argparse
import pygame
from chip8 import Chip8
import io
import wave
import math


def make_beep_sound(frequency=750, duration_ms=100, volume=0.5, samplerate=44100):
    n_samples = int(samplerate * duration_ms / 1000)
    buf = io.BytesIO()
    with wave.open(buf, 'wb') as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)  # 16-bit
        wf.setframerate(samplerate)
        for i in range(n_samples):
            t = i / samplerate
            sample = int(volume * 32767.0 * math.sin(2.0 * math.pi * frequency * t))
            wf.writeframesraw(sample.to_bytes(2, byteorder='little', signed=True))
    buf.seek(0)
    return pygame.mixer.Sound(buf)


KEYMAP = {
    pygame.K_x: 0x0,
    pygame.K_1: 0x1,
    pygame.K_2: 0x2,
    pygame.K_3: 0x3,
    pygame.K_q: 0x4,
    pygame.K_w: 0x5,
    pygame.K_e: 0x6,
    pygame.K_a: 0x7,
    pygame.K_s: 0x8,
    pygame.K_d: 0x9,
    pygame.K_z: 0xA,
    pygame.K_c: 0xB,
    pygame.K_4: 0xC,
    pygame.K_r: 0xD,
    pygame.K_f: 0xE,
    pygame.K_v: 0xF,
}


def draw_screen(screen, chip8, scale):
    screen.fill((0, 0, 0))
    for y in range(32):
        for x in range(64):
            if chip8.gfx[x + (y * 64)]:
                rect = pygame.Rect(x * scale, y * scale, scale, scale)
                pygame.draw.rect(screen, (255, 255, 255), rect)
    pygame.display.flip()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('rom', nargs='?', help='Path to ROM file')
    parser.add_argument('--scale', type=int, default=10, help='Pixel scale factor')
    parser.add_argument('--demo', action='store_true', help='Run built-in demo animation instead of loading a ROM')
    args = parser.parse_args()

    pygame.init()
    # Some pygame builds may not include the mixer module (e.g. minimal installs).
    mixer_available = False
    try:
        mixer = pygame.mixer
    except Exception:
        mixer_available = False
    else:
        try:
            mixer.pre_init(44100, -16, 1, 512)
            mixer.init()
            mixer_available = True
        except Exception:
            mixer_available = False

    pygame.display.set_caption('CHIP-8 Emulator')
    scale = args.scale
    screen = pygame.display.set_mode((64 * scale, 32 * scale))

    chip = Chip8()
    demo_mode = False
    if args.demo:
        demo_mode = True
    else:
        if not args.rom:
            print('Error: provide a ROM path or use --demo')
            return
        chip.load_rom(args.rom)

    clock = pygame.time.Clock()

    # timing: target CPU frequency (Hz) and timers
    cpu_hz = 700.0
    timer_hz = 60.0
    last_time = time.time()
    timer_acc = 0.0

    # prepare beep sound
    if mixer_available:
        try:
            beep = make_beep_sound()
        except Exception:
            beep = None
    else:
        beep = None

    sound_playing = False

    running = True

    # demo animation state
    demo_x = 0
    demo_dx = 1

    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False
                if event.key in KEYMAP:
                    chip.set_key(KEYMAP[event.key], True)
                # if waiting for key, pass key to emulator
                if chip.waiting_for_key and event.key in KEYMAP:
                    chip.set_key(KEYMAP[event.key], True)
            elif event.type == pygame.KEYUP:
                if event.key in KEYMAP:
                    chip.set_key(KEYMAP[event.key], False)

        # advance emulation by real time
        now = time.time()
        dt = now - last_time
        last_time = now

        if demo_mode:
            # simple animated demo: moving 8x8 block
            chip.gfx = [0] * (64 * 32)
            for yy in range(8):
                for xx in range(8):
                    px = (demo_x + xx) % 64
                    py = 12 + yy
                    chip.gfx[px + (py * 64)] = 1
            chip.draw_flag = True
            demo_x += demo_dx
            if demo_x <= 0 or demo_x >= 56:
                demo_dx = -demo_dx
        else:
            # run CPU cycles proportional to elapsed time
            cycles_to_run = int(cpu_hz * dt)
            for _ in range(max(1, cycles_to_run)):
                chip.cycle()

        # timers at 60Hz using accumulator
        timer_acc += dt
        while timer_acc >= (1.0 / timer_hz):
            chip.tick_timers()
            timer_acc -= (1.0 / timer_hz)

        if chip.draw_flag:
            draw_screen(screen, chip, scale)
            chip.draw_flag = False

        # sound: play while sound_timer > 0
        if chip.sound_timer > 0:
            if beep and not sound_playing:
                try:
                    beep.play(loops=-1)
                    sound_playing = True
                except Exception:
                    sound_playing = False
        else:
            if beep and sound_playing:
                try:
                    beep.stop()
                except Exception:
                    pass
                sound_playing = False

        clock.tick(60)

    pygame.quit()


if __name__ == '__main__':
    main()
