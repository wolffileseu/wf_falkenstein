"""The whole trailer as a list. Times are beats of the song counted from the drop, b(n) is the second.

(start, take, first frame, speed); a take that begins with "card:" is white text on black, None is the LED wall."""
BEAT, DROP = .4294, 29.55                  # measured from the drop to the last hit at 144.6 s
b = lambda n: DROP + n * BEAT
START, END, LAST = 0.0, 151.0, 144.6       # the song ends at 148.3, the wall keeps glowing a little longer


def beats(first, *items):
    """Takes one after the other: (take, beats, first frame, speed)."""
    out, n = [], first
    for take, k, *r in items:
        out.append((b(n), take, *(r + [0, 1][len(r):])))
        n += k
    return out, n


def cuts(boom):
    c = [(0, "storm", 0, .9), (4.4, "valley", 0, 1), (9.4, "road", 0, 1), (13.4, "tower", 0, .64),
         (17.2, "card:", 0, 1), (17.6, "card:ONE DATACENTER. ONE NIGHT.", 0, 1), (20.1, "card:SAVE THE ARCHIVE.", 0, 1), (22.35, "card:", 0, 1)]
    c += beats(-16, ("fence", 4, 8), ("gate", 4, 10), ("noc", 3, 10), ("f_charge", 3, 10), ("boom", 2, boom - 26, .5), ("boom", 4, boom, .8),
               ("c_yard", 4), ("f_blast", 4), ("f_squad", 4), ("entrance", 4, 0, 1.4), ("c_steps", 4), ("f_mantrap", 4), ("f_hall", 6, 20), ("f_noc", 4), ("racks", 2, 6, 1.2),
               ("f_racks", 3), ("aisle_red", 3), ("power", 2, 20, 1.5), ("f_steal", 6), ("tunnel_red", 4, 0, 1.4), ("north", 3), ("f_yard2", 4), ("f_yard3", 3))[0]
    c += beats(68, ("terminal", 4, 0, 1.6))[0] + [(60.47, "card:TRANSMIT IT TO THE WORLD.", 0, 1)]
    c += beats(76, ("hof_pc", 8, 0, 1.1), ("gold", 8), ("testers", 4), ("tester_board", 4, 60), ("cctv", 3, 0, 1))[0] + [(b(103), "card:THEN RUN.", 0, 1)]
    c += beats(108, ("c_uplink", 5), ("f_roof", 5), ("c_roof", 5), ("f_uplink", 4, 20), ("c_roof2", 5), ("f_roof2", 6), ("f_beam", 3, 0, .94), ("facade", 3), ("f_yard", 3), ("c_burn", 7),
               ("f_truck", 4), ("f_burn", 4), ("f_yard3", 3, 78), ("f_yard4", 6), ("f_yard2", 4, 64), ("c_yard", 3, 100), ("f_hall", 3, 130), ("aisle_cold", 3, 0, 1.4), ("storm", 3, 120),
               ("north", 2, 90), ("f_blast", 3, 100), ("f_noc", 3, 100), ("c_steps", 3, 112), ("c_roof", 3, 130), ("f_roof2", 2.7, 120))[0]
    c += [(b(203.7), "card:", 0, 1), (118.4, "card:GET TO THE TRUCK.", 0, 1)]
    c += beats(212, ("c_truck", 6, 60, 1.5), ("f_yard4", 3, 20), ("f_escort", 7, 60), ("road", 4, 120), ("c_truck2", 9), ("f_tunnel", 2, 0, .85), ("sign", 4.4, 0, .5))[0]
    c += [(b(247.4), "stand", 0, .9), (140.2, "card:", 0, 1), (140.7, "card:PLAY IT IN ENEMY TERRITORY.", 0, 1), (143.7, "card:", 0, 1), (LAST, None, 0, 1)]
    return c


def hard(c):
    """Cuts that get a flash and a shake: those in the two loud parts."""
    return [q[0] for q in c if b(4) <= q[0] < b(68) or b(108) <= q[0] < b(203) if not (q[1] or "").startswith("card")]
