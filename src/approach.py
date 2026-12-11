from vex import *
import math

brain = Brain()
wheel = Motor(Ports.PORT1, False)
dist = Distance(Ports.PORT8)

WHEEL_CIRC_M = 0.20
WHEEL_RADIUS_M = WHEEL_CIRC_M / (2.0 * math.pi)
MAX_RPM = 105.0
V_MAX = (MAX_RPM / 60.0) * WHEEL_CIRC_M
GRAVITY = 9.81
LATENCY_S = 0.08
SAFETY_FACTOR = 1.5
STOP_MARGIN_MM = 120.0
RESUME_MARGIN_MM = 132.0
MIN_CREEP_RPM = 8.0

STICTION_PCT = 18.0
MIN_DRIVE_PCT = 14.0
MAX_PCT = 95.0
KP_VEL = 0.35
KI_VEL = 1.2

PRESETS = (
    ("Normal", 1.5, 0.12, 0.045),
    ("Heavy", 3.0, 0.12, 0.045),
    ("Slippery", 1.5, 0.05, 0.045),
    ("Light", 0.8, 0.30, 0.060),
)


def clamp(val, lo, hi):
    if val < lo:
        return lo
    if val > hi:
        return hi
    return val


def line(row, txt, col=Color.WHITE):
    brain.screen.set_pen_color(col)
    brain.screen.set_cursor(row, 1)
    brain.screen.print("%-20s" % txt[:20])


def compute_model(mass_kg, mu, brake_torque_nm):
    f_fric = mu * mass_kg * GRAVITY
    f_motor = brake_torque_nm / WHEEL_RADIUS_M
    f_brake = min(f_fric, f_motor)
    a_max = f_brake / mass_kg
    a_safe = a_max / SAFETY_FACTOR
    d_react_mm = V_MAX * LATENCY_S * 1000.0
    d_ramp_mm = (V_MAX * V_MAX / a_safe) * 1000.0
    d_slow_start_mm = STOP_MARGIN_MM + d_react_mm + d_ramp_mm
    return a_max, a_safe, d_slow_start_mm


def median3(buf, val):
    buf.append(val)
    if len(buf) > 3:
        buf.pop(0)
    s = sorted(buf)
    return s[len(s) // 2]


def draw_static(preset, a_safe, d_slow, running, dist_ok):
    name, mass_kg, mu, _ = preset
    brain.screen.clear_screen()
    line(1, "%-8s %.1fkg u%.2f" % (name, mass_kg, mu), Color.CYAN)
    if not dist_ok:
        line(2, "NO DIST ON PORT 8", Color.RED)
        line(3, "Motor locked (BRAKE)", Color.YELLOW)
        line(4, "Check P8 cable", Color.WHITE)
        line(7, "Waiting for P8...", Color.GREEN)
        return
    line(3, "Slow@%3.0f Stop@%3.0f" % (d_slow, STOP_MARGIN_MM))
    line(6, "RUN (a=%.2fm/s2)" % a_safe if running else "PAUSED", Color.YELLOW if running else Color.RED)
    line(7, "L/R:Model C:Pause", Color.GREEN)


def draw_dynamic_step(step, detected, d_mm, cmd_rpm, act_rpm, state, running):
    if step == 0:
        if state == "TOO_CLOSE":
            d_txt, d_col = "Dist: CLOSE! STOP", Color.RED
        elif state == "STOP":
            d_txt, d_col = "Dist:%4.0fmm STOP" % d_mm, Color.RED
        elif state == "SLOW":
            d_txt, d_col = "Dist:%4.0fmm SLOW" % d_mm, Color.YELLOW
        elif detected:
            d_txt, d_col = "Dist:%4.0fmm MAX" % d_mm, Color.GREEN
        else:
            d_txt, d_col = "Dist: Clear  MAX", Color.GREEN
        line(2, d_txt, d_col)
    elif step == 1:
        line(4, "Cmd:%3.0f Act:%3.0frpm" % (cmd_rpm, act_rpm))
    else:
        bar_w = int(max(2, min(140, (cmd_rpm / MAX_RPM) * 140.0))) if running else 2
        bar_col = Color.RED if cmd_rpm <= 0.1 or not running else (Color.YELLOW if state == "SLOW" else Color.GREEN)
        brain.screen.set_pen_color(Color.BLACK)
        brain.screen.draw_rectangle(10, 64, 140, 8, Color.BLACK)
        brain.screen.set_pen_color(bar_col)
        brain.screen.draw_rectangle(10, 64, bar_w, 8, bar_col)


def main():
    brain.screen.set_font(FontType.MONO15)
    wheel.set_stopping(BRAKE)
    wheel.set_max_torque(100, PERCENT)
    wheel.stop(BRAKE)
    wheel.reset_position()
    brain.timer.clear()

    m_ok = bool(wheel.installed())
    d_ok = bool(dist.installed())
    print("[INIT] motor_p1=%s dist_p8=%s vmax=%.2fm/s (%.1frpm PI)" % (m_ok, d_ok, V_MAX, MAX_RPM))
    for nm, m, mu, tq in PRESETS:
        amax, asafe, dslow = compute_model(m, mu, tq)
        print("[MODEL] %-8s m=%.1fkg mu=%.2f amax=%.2f asafe=%.2f slow@%.0fmm stop@%.0fmm" % (nm, m, mu, amax, asafe, dslow, STOP_MARGIN_MM))
    print("[TEL_HDR] t_ms,preset,state,det,raw_mm,filt_mm,rawsz,close_hold,slow_mm,stop_mm,v_prop,v_kin,cmd_rpm,mot_cmd_rpm,act_rpm,act_pct,pos_deg,cur_a,loop_ms,batt_v")

    p_idx = 0
    running = True
    close_hold = False
    stopped_at_margin = False
    last_valid_mm = 9999.0
    filt_buf = []
    d_mm = 9999.0
    pl = pr = pc = False
    prev_state = "INIT"
    prev_ch = False
    prev_dist_ok = None
    static_dirty = True
    ui_step = 0
    vel_i = 0.0
    last_pct = -1.0
    motor_moving = False
    max_loop_ms = 0
    t_prev = int(brain.timer.time(MSEC))
    tick = 0

    while True:
        t_now = int(brain.timer.time(MSEC))
        loop_ms = t_now - t_prev
        t_prev = t_now
        dt_s = loop_ms / 1000.0 if loop_ms > 0 else 0.02
        if loop_ms > max_loop_ms:
            max_loop_ms = loop_ms

        ln = bool(brain.buttonLeft.pressing())
        rn = bool(brain.buttonRight.pressing())
        cn = bool(brain.buttonCheck.pressing())

        if ln and not pl:
            p_idx = (p_idx - 1) % len(PRESETS)
            nm, m, mu, tq = PRESETS[p_idx]
            amax, asafe, dslow = compute_model(m, mu, tq)
            static_dirty = True
            print("[EVT] t=%d preset->%s m=%.1f mu=%.2f amax=%.2f asafe=%.2f slow=%.0f" % (t_now, nm, m, mu, amax, asafe, dslow))
        elif rn and not pr:
            p_idx = (p_idx + 1) % len(PRESETS)
            nm, m, mu, tq = PRESETS[p_idx]
            amax, asafe, dslow = compute_model(m, mu, tq)
            static_dirty = True
            print("[EVT] t=%d preset->%s m=%.1f mu=%.2f amax=%.2f asafe=%.2f slow=%.0f" % (t_now, nm, m, mu, amax, asafe, dslow))

        if cn and not pc:
            running = not running
            close_hold = False
            stopped_at_margin = False
            static_dirty = True
            print("[EVT] t=%d running=%s" % (t_now, running))

        pl, pr, pc = ln, rn, cn

        preset = PRESETS[p_idx]
        _, mass_kg, mu, tq = preset
        _, a_safe, d_slow = compute_model(mass_kg, mu, tq)

        dist_ok = bool(dist.installed())
        if prev_dist_ok is not None and dist_ok != prev_dist_ok:
            static_dirty = True
        prev_dist_ok = dist_ok

        detected = False
        raw_mm = -1.0
        filt_mm = -1.0
        rawsz = 0
        if dist_ok:
            detected = bool(dist.is_object_detected())
            raw_mm = float(dist.object_distance(MM))
            if detected:
                rawsz = int(dist.object_rawsize())
                d_mm = median3(filt_buf, raw_mm)
                filt_mm = d_mm
                last_valid_mm = d_mm
                if close_hold and d_mm > STOP_MARGIN_MM + 20.0:
                    close_hold = False
                if d_mm <= STOP_MARGIN_MM:
                    stopped_at_margin = True
                elif d_mm >= RESUME_MARGIN_MM:
                    stopped_at_margin = False
            else:
                filt_buf = []
                stopped_at_margin = False
                if last_valid_mm < 45.0:
                    close_hold = True
                else:
                    last_valid_mm = 9999.0
        else:
            filt_buf = []
            stopped_at_margin = False

        cmd_rpm = 0.0
        v_prop = 0.0
        v_kin = 0.0
        state = "NO_DIST"
        if not dist_ok:
            state = "NO_DIST"
        elif not running:
            state = "PAUSED"
        elif close_hold:
            state = "TOO_CLOSE"
        elif not detected or d_mm >= d_slow:
            v_prop = V_MAX
            v_kin = V_MAX
            cmd_rpm = MAX_RPM
            state = "MAX"
        elif stopped_at_margin:
            state = "STOP"
        else:
            err_mm = d_mm - STOP_MARGIN_MM
            zone_mm = d_slow - STOP_MARGIN_MM
            v_prop = V_MAX * (err_mm / zone_mm)
            b = a_safe * LATENCY_S
            v_kin = -b + math.sqrt(b * b + 2.0 * a_safe * (err_mm / 1000.0))
            v_cmd = min(V_MAX, v_prop, v_kin)
            cmd_rpm = (v_cmd / WHEEL_CIRC_M) * 60.0
            if err_mm > 8.0 and cmd_rpm < MIN_CREEP_RPM:
                cmd_rpm = MIN_CREEP_RPM
            state = "SLOW"

        act_rpm = float(wheel.velocity(RPM))

        if cmd_rpm <= 0.1:
            vel_i = 0.0
            if motor_moving:
                wheel.stop(BRAKE)
                motor_moving = False
                last_pct = -1.0
        else:
            ff_pct = STICTION_PCT + (cmd_rpm / MAX_RPM) * (84.0 - STICTION_PCT)
            err = cmd_rpm - act_rpm
            if state == "SLOW" and err < -3.0 and vel_i > 0.0:
                vel_i = 0.0
            u_raw = ff_pct + KP_VEL * err + vel_i
            if not ((u_raw >= MAX_PCT and err > 0.0) or (u_raw <= MIN_DRIVE_PCT and err < 0.0)):
                vel_i = clamp(vel_i + KI_VEL * err * dt_s, -20.0, 25.0)
            u_pct = clamp(ff_pct + KP_VEL * err + vel_i, MIN_DRIVE_PCT, MAX_PCT)
            if (not motor_moving) or abs(u_pct - last_pct) >= 1.0:
                wheel.set_velocity(u_pct, PERCENT)
                if not motor_moving:
                    wheel.spin(FORWARD)
                last_pct = u_pct
                motor_moving = True

        mot_cmd_rpm = float(wheel.command(RPM))
        act_pct = float(wheel.velocity(PERCENT))
        pos_deg = float(wheel.position(DEGREES))
        cur_a = float(wheel.current(CurrentUnits.AMP))
        batt_v = float(brain.battery.voltage(VOLT))

        state_changed = state != prev_state
        if state_changed or close_hold != prev_ch:
            print(
                "[EVT] t=%d state %s->%s raw=%.0f filt=%.0f det=%d ch=%d cmd=%.1f act=%.1f"
                % (t_now, prev_state, state, raw_mm, filt_mm, 1 if detected else 0, 1 if close_hold else 0, cmd_rpm, act_rpm)
            )

        if static_dirty:
            draw_static(preset, a_safe, d_slow, running, dist_ok)
            static_dirty = False
            if dist_ok:
                draw_dynamic_step(0, detected, d_mm, cmd_rpm, act_rpm, state, running)
        elif dist_ok and tick % 3 == 0:
            draw_dynamic_step(ui_step, detected, d_mm, cmd_rpm, act_rpm, state, running)
            ui_step = (ui_step + 1) % 3

        if tick % 5 == 0 or state_changed:
            print(
                "[TEL] %d,%s,%s,%d,%.1f,%.1f,%d,%d,%.0f,%.0f,%.3f,%.3f,%.1f,%.1f,%.1f,%.1f,%.1f,%.2f,%d,%.2f"
                % (
                    t_now,
                    preset[0],
                    state,
                    1 if detected else 0,
                    raw_mm,
                    filt_mm,
                    rawsz,
                    1 if close_hold else 0,
                    d_slow,
                    STOP_MARGIN_MM,
                    v_prop,
                    v_kin,
                    cmd_rpm,
                    mot_cmd_rpm,
                    act_rpm,
                    act_pct,
                    pos_deg,
                    cur_a,
                    max_loop_ms,
                    batt_v,
                )
            )
            max_loop_ms = 0

        prev_state = state
        prev_ch = close_hold
        tick += 1
        wait(20, MSEC)


main()
