"""Port 1 Smart Motor wheel test for VEX IQ (2nd gen) Brain.

Startup:
- Checks Port 1 motor connection, resets encoder, spins +360 deg then -360 deg
Interactive loop:
- Hold Right button: spin forward (40%)
- Hold Left button:  spin reverse (40%)
- Press Check button: spin +1 full turn (360 deg at 60 RPM)
"""

from vex import *

brain = Brain()
wheel = Motor(Ports.PORT1, False)


def draw_line(row, text, color=Color.WHITE):
    brain.screen.set_pen_color(color)
    brain.screen.set_cursor(row, 1)
    brain.screen.print(text[:20])


def render_status(state, pos_deg, vel_rpm):
    brain.screen.clear_screen()
    draw_line(1, "Port 1 Wheel", Color.CYAN)
    draw_line(2, "State: " + state, Color.YELLOW)
    draw_line(3, "Pos: %7.1f deg" % pos_deg, Color.WHITE)
    draw_line(4, "Vel: %7.1f rpm" % vel_rpm, Color.WHITE)
    draw_line(6, "L:Rev R:Fwd", Color.GREEN)
    draw_line(7, "Check: +1 Turn", Color.GREEN)
    brain.screen.render()


def main():
    brain.screen.set_font(FontType.MONO15)
    installed = bool(wheel.installed())
    print("[WHEEL] port=1 installed=%s" % installed)

    wheel.set_stopping(BRAKE)
    wheel.reset_position()

    start_pos = float(wheel.position(DEGREES))
    print("[WHEEL] start pos=%.1f deg" % start_pos)

    render_status("Fwd 360...", start_pos, 0.0)
    wheel.spin_for(FORWARD, 360, DEGREES, 40, RPM)
    fwd_pos = float(wheel.position(DEGREES))
    print("[WHEEL] after forward 360: pos=%.1f deg" % fwd_pos)

    wait(500, MSEC)

    render_status("Rev 360...", fwd_pos, 0.0)
    wheel.spin_for(REVERSE, 360, DEGREES, 40, RPM)
    rev_pos = float(wheel.position(DEGREES))
    print("[WHEEL] after reverse 360: pos=%.1f deg" % rev_pos)

    wait(500, MSEC)

    prev_check = False
    tick = 0

    while True:
        left_now = bool(brain.buttonLeft.pressing())
        right_now = bool(brain.buttonRight.pressing())
        check_now = bool(brain.buttonCheck.pressing())

        if check_now and not prev_check:
            render_status("+1 Turn...", float(wheel.position(DEGREES)), float(wheel.velocity(RPM)))
            wheel.spin_for(FORWARD, 360, DEGREES, 60, RPM)
            print("[WHEEL] check +1 turn done: pos=%.1f deg" % float(wheel.position(DEGREES)))
            state = "Idle"
        elif right_now and not left_now:
            wheel.spin(FORWARD, 40, PERCENT)
            state = "Forward 40%"
        elif left_now and not right_now:
            wheel.spin(REVERSE, 40, PERCENT)
            state = "Reverse 40%"
        else:
            wheel.stop()
            state = "Idle"

        prev_check = check_now

        pos_deg = float(wheel.position(DEGREES))
        vel_rpm = float(wheel.velocity(RPM))
        render_status(state, pos_deg, vel_rpm)

        if tick % 10 == 0:
            print(
                "[WHEEL] installed=%s state=%s pos=%.1f deg vel=%.1f rpm"
                % (installed, state, pos_deg, vel_rpm)
            )

        tick += 1
        wait(100, MSEC)


main()
