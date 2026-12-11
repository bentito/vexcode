from vex import *
import gc

brain = Brain()
PORTS = ((7, Ports.PORT7), (8, Ports.PORT8), (9, Ports.PORT9), (10, Ports.PORT10))
TCOLS = (
    (Color.RED, "RED"),
    (Color.GREEN, "GREEN"),
    (Color.BLUE, "BLUE"),
    (Color.YELLOW, "YEL"),
    (Color.PURPLE, "PURP"),
    (Color.CYAN, "CYAN"),
    (None, "OFF"),
)
CNAMES = (
    (Color.RED, "RED"),
    (Color.GREEN, "GREEN"),
    (Color.BLUE, "BLUE"),
    (Color.YELLOW, "YELLOW"),
    (Color.ORANGE, "ORANGE"),
    (Color.PURPLE, "PURPLE"),
    (Color.CYAN, "CYAN"),
    (Color.WHITE, "WHITE"),
    (Color.BLACK, "BLACK"),
    (Color.VIOLET, "VIOLET"),
)


def line(row, txt, col=Color.WHITE):
    brain.screen.set_pen_color(col)
    brain.screen.set_cursor(row, 1)
    brain.screen.print(txt[:20])


def cname(c):
    for ref, nm in CNAMES:
        if c == ref:
            return nm
    return str(c)[:7]


def sname(sz):
    if sz == ObjectSizeType.LARGE:
        return "LRG"
    if sz == ObjectSizeType.MEDIUM:
        return "MED"
    if sz == ObjectSizeType.SMALL:
        return "SML"
    return "NONE"


def probe(pnum, pid):
    d = Touchled(pid)
    if d.installed():
        d.on(Color.GREEN)
        return [pnum, "TouchLED", d, 0, False, 1, True, False]
    d = Bumper(pid)
    if d.installed():
        return [pnum, "Bumper", d, 0, False, 0, False, False]
    d = Distance(pid)
    if d.installed():
        return [pnum, "Distance", d, 0, False, 0, False, False]
    d = Optical(pid)
    if d.installed():
        d.set_light(LedStateType.ON)
        return [pnum, "Optical", d, 0, False, 0, True, False]
    d = ColorSensor(pid)
    if d.installed():
        d.set_light(LedStateType.ON)
        return [pnum, "Color", d, 0, False, 0, True, False]
    d = Sonar(pid)
    if d.installed():
        return [pnum, "Sonar", d, 0, False, 0, False, False]
    d = Gyro(pid)
    if d.installed():
        d.calibrate()
        while d.is_calibrating():
            wait(25, MSEC)
        return [pnum, "Gyro", d, 0, False, 0, False, False]
    d = Motor(pid, False)
    if d.installed():
        return [pnum, "Motor", d, 0, False, 0, False, False]
    return [pnum, "None", None, 0, False, 0, False, False]


def cycle_touch(s, beep=True):
    s[5] = (s[5] + 1) % len(TCOLS)
    col, nm = TCOLS[s[5]]
    if col is None:
        s[2].off()
    else:
        s[2].on(col)
    if beep:
        brain.play_note(3, 2, 80)
    return nm


def check_events(sens):
    for s in sens:
        k, d = s[1], s[2]
        if d is None:
            continue
        if k == "TouchLED" or k == "Bumper":
            p = bool(d.pressing())
            if p and not s[4]:
                s[3] += 1
                if k == "TouchLED":
                    nm = cycle_touch(s, True)
                    print("[EVENT] P%d TouchLED #%d -> %s" % (s[0], s[3], nm))
                else:
                    brain.play_note(3, 0, 80)
                    print("[EVENT] P%d Bumper #%d" % (s[0], s[3]))
            s[4] = p


def do_check(sens, fport):
    for s in sens:
        if fport is not None and s[0] != fport:
            continue
        k, d = s[1], s[2]
        if d is None:
            continue
        if k == "TouchLED":
            print("[TEST] P%d TouchLED -> %s" % (s[0], cycle_touch(s, True)))
        elif k == "Bumper":
            s[3] = 0
            brain.play_note(3, 2, 60)
            print("[TEST] P%d Bumper reset" % s[0])
        elif k == "Optical" or k == "Color":
            s[6] = not s[6]
            d.set_light(LedStateType.ON if s[6] else LedStateType.OFF)
            brain.play_note(3, 2, 60)
            print("[TEST] P%d %s LED=%s" % (s[0], k, "ON" if s[6] else "OFF"))
        elif k == "Distance" or k == "Sonar":
            s[7] = not s[7]
            brain.play_note(3, 2, 60)
            print("[TEST] P%d %s unit=%s" % (s[0], k, "IN" if s[7] else "MM"))
        elif k == "Gyro":
            d.reset_heading()
            d.reset_rotation()
            brain.play_note(3, 2, 60)


def draw_all(sens):
    brain.screen.clear_screen()
    line(1, "Sensors P7-P10", Color.CYAN)
    for i, s in enumerate(sens):
        p, k, d = s[0], s[1], s[2]
        col = Color.WHITE
        if d is None:
            txt = "P%-2d (none)" % p
        elif k == "TouchLED":
            pr = bool(d.pressing())
            if pr:
                col = Color.YELLOW
            txt = "P%-2d Touch:%s #%d" % (p, TCOLS[s[5]][1], s[3])
        elif k == "Bumper":
            pr = bool(d.pressing())
            if pr:
                col = Color.YELLOW
            txt = "P%-2d Bump:%s #%d" % (p, "HIT!" if pr else "Open", s[3])
        elif k == "Distance":
            if d.is_object_detected():
                if s[7]:
                    txt = "P%-2d Dist:%4.1fin %s" % (p, float(d.object_distance(INCHES)), sname(d.object_size()))
                else:
                    txt = "P%-2d Dist:%4dmm %s" % (p, int(d.object_distance(MM)), sname(d.object_size()))
            else:
                txt = "P%-2d Dist: No obj" % p
        elif k == "Optical" or k == "Color":
            if d.is_near_object():
                col = Color.YELLOW
                txt = "P%-2d Opt:%-6s h%3d" % (p, cname(d.color())[:6], int(d.hue()))
            else:
                txt = "P%-2d Opt:Far b=%2d%%" % (p, int(d.brightness()))
        elif k == "Sonar":
            txt = "P%-2d Son:%4dmm" % (p, int(d.distance(MM))) if d.is_object_detected() else "P%-2d Son: No obj" % p
        elif k == "Gyro":
            txt = "P%-2d Gyro:%5.1fd" % (p, float(d.heading()))
        else:
            txt = "P%-2d %s" % (p, k)
        line(2 + i, txt, col)
    line(7, "L/R:Inspect C:Test", Color.GREEN)
    brain.screen.render()


def draw_one(s):
    p, k, d = s[0], s[1], s[2]
    brain.screen.clear_screen()
    line(1, "Port %d: %s" % (p, k), Color.CYAN)
    act = "Test"
    if d is None:
        line(3, "No sensor found", Color.YELLOW)
    elif k == "TouchLED":
        pr = bool(d.pressing())
        line(2, "Pressed: %s" % ("YES" if pr else "no"), Color.YELLOW if pr else Color.WHITE)
        line(3, "Color  : %s" % TCOLS[s[5]][1])
        line(4, "Taps   : %d" % s[3])
        line(6, "Tap glowing pad", Color.YELLOW)
        act = "Color"
    elif k == "Bumper":
        pr = bool(d.pressing())
        line(2, "Pressed: %s" % ("YES!" if pr else "no"), Color.YELLOW if pr else Color.WHITE)
        line(3, "Count  : %d" % s[3])
        line(6, "Push front switch", Color.YELLOW)
        act = "Reset"
    elif k == "Distance":
        if d.is_object_detected():
            mm = float(d.object_distance(MM))
            line(2, "Dist: %.0fmm %.1fin" % (mm, float(d.object_distance(INCHES))))
            line(3, "Size: %s (raw %d)" % (sname(d.object_size()), int(d.object_rawsize())))
            line(4, "Vel : %+.2f m/s" % float(d.object_velocity()))
            w = int(max(4, min(140, (1000.0 - min(mm, 1000.0)) * 0.14)))
            brain.screen.set_pen_color(Color.GREEN)
            brain.screen.draw_rectangle(10, 68, w, 8, Color.GREEN)
        else:
            line(2, "No object in range")
        line(6, "Move hand in front", Color.YELLOW)
        act = "Unit"
    elif k == "Optical" or k == "Color":
        nr = bool(d.is_near_object())
        line(2, "Near : %s" % ("YES" if nr else "no"), Color.YELLOW if nr else Color.WHITE)
        line(3, "Color: %s" % cname(d.color()))
        line(4, "Hue:%3.0f Brt:%3.0f%%" % (float(d.hue()), float(d.brightness())))
        line(5, "LED  : %s" % ("ON" if s[6] else "OFF"))
        line(6, "Hold color near LED", Color.YELLOW)
        act = "LED"
    elif k == "Gyro":
        line(2, "Hdg: %.1f deg" % float(d.heading()))
        line(3, "Rot: %.1f deg" % float(d.rotation()))
        line(6, "Rotate sensor", Color.YELLOW)
        act = "Zero"
    line(7, "L/R:Next C:" + act, Color.GREEN)
    brain.screen.render()


def log_line(sens):
    out = []
    for s in sens:
        p, k, d = s[0], s[1], s[2]
        if d is None:
            out.append("P%d=none" % p)
        elif k == "TouchLED":
            out.append("P%d=TouchLED(%s,press=%s,taps=%d)" % (p, TCOLS[s[5]][1], bool(d.pressing()), s[3]))
        elif k == "Bumper":
            out.append("P%d=Bumper(press=%s,cnt=%d)" % (p, bool(d.pressing()), s[3]))
        elif k == "Distance":
            if d.is_object_detected():
                out.append("P%d=Distance(%.0fmm,%s)" % (p, float(d.object_distance(MM)), sname(d.object_size())))
            else:
                out.append("P%d=Distance(none)" % p)
        elif k == "Optical" or k == "Color":
            out.append("P%d=%s(near=%s,col=%s,hue=%.0f,brt=%.0f%%)" % (p, k, bool(d.is_near_object()), cname(d.color()), float(d.hue()), float(d.brightness())))
        else:
            out.append("P%d=%s" % (p, k))
    print("[SENS] " + " | ".join(out))


def main():
    brain.screen.set_font(FontType.MONO15)
    brain.screen.clear_screen()
    line(2, "Scanning P7-P10...", Color.CYAN)
    brain.screen.render()

    sens = []
    print("[DETECT] === Smart Ports 7-10 ===")
    for pnum, pid in PORTS:
        s = probe(pnum, pid)
        sens.append(s)
        print("[DETECT] Port %2d: %s" % (pnum, s[1]))
    gc.collect()

    views = (None, 7, 8, 9, 10)
    vi = 0
    pl = pr = pc = False
    tick = 0

    while True:
        ln = bool(brain.buttonLeft.pressing())
        rn = bool(brain.buttonRight.pressing())
        cn = bool(brain.buttonCheck.pressing())

        if ln and not pl:
            vi = (vi - 1) % 5
            print("[VIEW] -> " + ("ALL" if views[vi] is None else "Port %d" % views[vi]))
        elif rn and not pr:
            vi = (vi + 1) % 5
            print("[VIEW] -> " + ("ALL" if views[vi] is None else "Port %d" % views[vi]))
        if cn and not pc:
            do_check(sens, views[vi])

        pl, pr, pc = ln, rn, cn
        check_events(sens)

        if views[vi] is None:
            draw_all(sens)
        else:
            draw_one(sens[vi - 1])

        if tick % 10 == 0:
            log_line(sens)
        tick += 1
        wait(100, MSEC)


main()
