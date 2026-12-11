from vex import *

brain = Brain()
wheel = Motor(Ports.PORT1, False)


def sample(tag, t0):
    print(
        "[DIAG] %s,t=%d,pos=%.1f,vel=%.1f,cmd=%.1f,mcur=%.2f,temp=%.1fC,trq=%.2f,bv=%.2fV,bcur=%.2f"
        % (
            tag,
            int(brain.timer.time(MSEC)) - t0,
            float(wheel.position(DEGREES)),
            float(wheel.velocity(RPM)),
            float(wheel.command(RPM)),
            float(wheel.current(CurrentUnits.AMP)),
            float(wheel.temperature(TemperatureUnits.CELSIUS)),
            float(wheel.torque(TorqueUnits.NM)),
            float(brain.battery.voltage(VOLT)),
            float(brain.battery.current(CurrentUnits.AMP)),
        )
    )


def run_test(tag, fn):
    wheel.reset_position()
    t0 = int(brain.timer.time(MSEC))
    try:
        fn()
    except Exception as exc:
        print("[DIAG_ERR] %s: %s" % (tag, exc))
        wheel.stop(BRAKE)
        wait(250, MSEC)
        return
    for _ in range(4):
        wait(250, MSEC)
        sample(tag, t0)
    wheel.stop(BRAKE)
    wait(250, MSEC)


def t_setvel_fwd():
    wheel.set_velocity(100, PERCENT)
    wheel.spin(FORWARD)


def t_rev_100():
    wheel.spin(REVERSE, 100, PERCENT)


def t_volt_7():
    wheel.spin(FORWARD, 7.0, VOLT)


def t_fwd_50():
    wheel.spin(FORWARD, 50, PERCENT)


def main():
    wait(600, MSEC)
    brain.timer.clear()
    wheel.set_stopping(BRAKE)
    wheel.set_max_torque(100, PERCENT)
    wheel.stop(BRAKE)
    print("[DIAG_INIT] batt=%d%% motor=%s" % (int(brain.battery.capacity()), bool(wheel.installed())))

    t0 = int(brain.timer.time(MSEC))
    for _ in range(2):
        wait(250, MSEC)
        sample("idle", t0)

    run_test("setvel_fwd_100", t_setvel_fwd)
    run_test("rev_100", t_rev_100)
    run_test("volt_7", t_volt_7)
    run_test("fwd_50", t_fwd_50)
    print("[DIAG_DONE]")


main()
