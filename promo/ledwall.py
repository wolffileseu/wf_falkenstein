"""End card: a dark wall of servers whose status lights form the words on the beat."""
import cv2
import numpy as np

GLYPH = {k: [int(q, 16) for q in v.split()] for k, v in {
    "A": "0E 11 11 1F 11 11 11", "E": "1F 10 10 1E 10 10 1F", "F": "1F 10 10 1E 10 10 10", "I": "0E 04 04 04 04 04 0E", "K": "11 12 14 18 14 12 11",
    "L": "10 10 10 10 10 10 1F", "N": "11 19 19 15 13 13 11", "O": "0E 11 11 11 11 11 0E", "P": "1E 11 11 1E 10 10 10", "R": "1E 11 11 1E 14 12 11",
    "S": "0F 10 10 0E 01 01 1E", "T": "1F 04 04 04 04 04 04", "U": "11 11 11 11 11 11 0E", "a": "00 00 0E 01 0F 11 0F", "b": "10 10 1E 11 11 11 1E",
    "c": "00 00 0E 10 10 11 0E", "d": "01 01 0F 11 11 11 0F", "e": "00 00 0E 11 1F 10 0E", "h": "10 10 1E 11 11 11 11", "k": "10 10 12 14 18 14 12",
    "l": "0C 04 04 04 04 04 0E", "p": "00 00 1E 11 1E 10 10", "r": "00 00 16 19 10 10 10", "s": "00 00 0F 10 0E 01 1E", "t": "08 08 1C 08 08 09 06",
    "u": "00 00 11 11 11 13 0D", "w": "00 00 11 11 15 15 0A", "y": "00 00 11 11 0F 01 0E", ":": "00 04 04 00 04 04 00", "/": "01 01 02 04 08 10 10",
    ".": "00 00 00 00 00 0C 0C", " ": "00 00 00 00 00 00 00"}.items()}
COLS, ROWS = 160, 90
ICE, AMBER, GREEN, BLUE = (np.array(q, np.float32) for q in ((1.0, .95, .72), (.05, .48, 1.2), (.35, 1.1, .22), (1.2, .45, .10)))     # blue, green, red
#        text                row  size  colour  beat of its start
LINES = [("FALKENSTEIN", 19, 2, ICE, 0), ("OPERATION: UPLINK", 38, 1, AMBER, 1), ("created by wahke", 53, 1, GREEN, 2), ("https://wahke.lu", 63, 1, GREEN, 3)]


def mask(text, row, size):
    m = np.zeros((ROWS, COLS), bool)
    w = (len(text) * 6 - 1) * size
    x = (COLS - w) // 2
    for c in text:
        g = np.array([[v >> (4 - i) & 1 for i in range(5)] for v in GLYPH[c]], bool)
        g = np.kron(g, np.ones((size, size), bool))
        m[row:row + g.shape[0], x:x + g.shape[1]] |= g
        x += 6 * size
    return m


MASKS = [mask(*q[:3]) for q in LINES]
R = np.random.default_rng(11)
KIND, RATE, PHASE, LATE = R.random((ROWS, COLS)), R.uniform(2, 9, (ROWS, COLS)), R.random((ROWS, COLS)), R.random((ROWS, COLS))
SPARSE = R.random((ROWS, COLS)) < .30
yy, xx = np.mgrid[0:ROWS, 0:COLS].astype(np.float32)
DIST = np.hypot(xx - COLS / 2, (yy - 26) * 1.5)


def wall(t, W, H, beat):
    """Linear light picture (blue, green, red) of the wall, t seconds after the hit."""
    tick = np.floor(t * RATE + PHASE * 9)
    blink = (np.sin(tick * 12.9898 + PHASE * 78.233) * 43758.5453) % 1 > .5
    col = np.where((KIND < .68)[..., None], GREEN, np.where((KIND < .88)[..., None], AMBER, BLUE)).astype(np.float32)
    lit = (SPARSE & blink) * (.30 * np.exp(-t * 1.1) + .10)
    wave = np.exp(-((DIST - t * 210) / 7) ** 2) * np.exp(-t * 1.5)                      # the hit runs through the wall as a ring
    led = col * (lit + wave * 1.1)[..., None]
    text = np.zeros((ROWS, COLS), bool)
    for (_, _, _, c, b), m in zip(LINES, MASKS):
        u = t - b * beat
        text |= m & (u >= 0)
        if u < 0:
            continue
        on = m & (LATE * .16 <= u)                                                       # the lights catch on one after the other
        led = np.where(on[..., None], c * (1.0 + 1.5 * np.exp(-u * 7)) * (.93 + .07 * PHASE[..., None]), led)
    near = cv2.dilate(text.astype(np.uint8), np.ones((3, 5), np.uint8)) > 0
    led[near & ~text] *= .08                                                             # calm surroundings keep the words readable
    p = 16                                                                               # pixels per light at 2560 x 1440
    px = np.zeros((p, p), np.float32); px[4:12, 3:13] = 1; px = cv2.GaussianBlur(px, (0, 0), 1.0)
    im = (led[:, None, :, None, :] * px[None, :, None, :, None]).reshape(ROWS * p, COLS * p, 3)
    # the servers behind: units, rails and holes, only visible in the glow of the lights
    y, x = np.mgrid[0:ROWS * p, 0:COLS * p]
    metal = np.full(im.shape[:2], .055, np.float32)
    metal[y % 80 < 3] = .012; metal[y % 80 == 3] = .13
    rail = x % 512
    metal[rail < 26] = .025; metal[(rail == 26) | (rail == 511)] = .12
    metal[(rail > 40) & (rail < 500) & (y % 80 > 12) & (y % 80 < 72) & ((x // 4 + y // 4) % 2 == 0)] *= .6
    glow = cv2.resize(cv2.GaussianBlur(led, (0, 0), 4.5), (COLS * p, ROWS * p))
    im += metal[..., None] * (glow * 5 + .10)
    k = 1.0 + .012 * t
    M = cv2.getRotationMatrix2D((COLS * p / 2, ROWS * p / 2), 0, k)
    im = cv2.warpAffine(im, M, (COLS * p, ROWS * p), flags=cv2.INTER_LINEAR)
    return cv2.resize(im, (W, H), interpolation=cv2.INTER_AREA)
