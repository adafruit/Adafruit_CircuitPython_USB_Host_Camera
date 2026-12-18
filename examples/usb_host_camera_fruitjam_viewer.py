# SPDX-FileCopyrightText: Copyright (c) 2026 Tim Cocks for Adafruit Industries
#
# SPDX-License-Identifier: MIT
"""Show a USB webcam on the Fruit Jam's DVI output. Press button 1 to save
the current picture to /saves (the CPSAVES drive)."""

import sys
import time

import board
import displayio
import framebufferio
import keypad
import picodvi
import supervisor

import adafruit_usb_host_camera

WIDTH, HEIGHT = 320, 240

# Release any display and its resources kept from an earlier run.
if sys.implementation.version[0] < 11:
    displayio.release_displays()
elif supervisor.runtime.display:
    supervisor.runtime.display.deinit()
framebuffer = picodvi.Framebuffer(
    WIDTH,
    HEIGHT,
    clk_dp=board.CKP,
    clk_dn=board.CKN,
    red_dp=board.D0P,
    red_dn=board.D0N,
    green_dp=board.D1P,
    green_dn=board.D1N,
    blue_dp=board.D2P,
    blue_dn=board.D2N,
    color_depth=16,
)
display = framebufferio.FramebufferDisplay(framebuffer, auto_refresh=False)
# Show the REPL and errors on this display.
if sys.implementation.version[0] >= 11:
    supervisor.runtime.display = display

buttons = keypad.Keys((board.BUTTON1,), value_when_pressed=False, pull=True)

camera = None
while camera is None:
    try:
        # Finds the camera among the attached devices (a keyboard, a mouse...)
        camera = adafruit_usb_host_camera.UVCCamera()
    except ValueError:
        time.sleep(1)

mode = camera.find_mode(WIDTH, HEIGHT)
camera.start(mode)

# The first access captures a frame and creates the bitmap.
bitmap = None
while bitmap is None:
    try:
        bitmap = camera.bitmap
    except RuntimeError:
        pass  # no complete frame in time; keep trying
shader = displayio.ColorConverter(input_colorspace=displayio.Colorspace.RGB565_SWAPPED)
group = displayio.Group()
group.append(displayio.TileGrid(bitmap, pixel_shader=shader))
display.root_group = group

photo = 0
while True:
    try:
        camera.update_bitmap()
    except RuntimeError:
        continue  # no complete frame in time; keep trying
    display.refresh()

    event = buttons.events.get()
    if event and event.pressed:
        path = f"/saves/photo_{photo}.jpg"
        camera.save_jpeg(path)
        print("Saved", path)
        photo += 1
