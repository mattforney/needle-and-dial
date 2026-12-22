"""KOTW's hour, laid out: where each recording stops for the station's news, weather and commercials, and when it goes on.

Matt's calls of 11 Dec 2026: every hour NND News Radio, at least a minute of commercials and a minute of weather, "then
adding commercials and fillers as necessary so the programming fits within hour-long blocks". So nothing here is a
network's clock: a show stops where its own breaks were (they're cut out, tools/kotw_points.py), or at the end of a song
or of a sentence, and the breaks take what an hour's programs leave, shared out among them.

Times are whole seconds, counted from wherever the caller counts them (tools/kotw_week.py: from the day's midnight,
Central). What a day plays is a list of atoms, in order: a stretch of a recording between two places it may stop,
  {'a', 'b'}    from and to, seconds into its file; x, which recording it's from (any key: the next atom goes straight on
                from this one only where x is the same and its a is this one's b);
  {'q'}         what a break after it costs, 0 a natural one (its own break, a program's end) to 10 a poor one;
  {'hard'}      whether the sound can't run on into the next atom (its own break cut out, a file's or a program's end):
                without a break there, the station's liner goes between;
  {'keep'}      what leaving it with the liner alone costs.
lay() places them between marks, the times the station's own news is due: the least cost over the whole stretch of day,
by dynamic programming. live() keeps a tape that gives the time to its own clock.
"""
import math
from operator import add

LEAD, LINER = 2, 12  # seconds a piece loads before it sounds, and the liner before a show comes back (src/engine)
JOIN = LEAD + LINER  # the least there can be between two pieces
HOURLY = 1 + 12 + LINER + LEAD  # what the top of the hour takes out of a ball game: the legal ID and the liner, a second lost before them
TAIL = 3  # the least a piece ends before a top of the hour (its length on the air is a whole number of seconds, rounded up)
TOP, TOP_NEWS, NEWS = 305, 485, 200  # from the top of the hour to a show's sound: the news, commercials and the weather (of 290 to 330, the length that leaves its commercials the least dead air); with KOTW News too; and what KOTW News takes in a break of its own
EARLY, LATE = 120, 170  # how long before a newscast's time its break may start, and after (src/engine's NEWS_LATE, 180)
SHORT, LONG = 44, 330  # a break worth stopping for, and the longest there should be
MOST = 6  # breaks between two marks, at most
BRIEF, AHEAD = 60, 90  # a stretch of a show shorter than this between two breaks is hardly there; nor is what a tape on its own clock has before a newscast
AIR = 0.5  # what a minute of break costs in an hour of records


def break_cost(s):
    """What a break of s seconds costs: nothing from about one to nearly three minutes."""
    if s < SHORT:
        return 25.0
    if s < 75:
        return 3 * (75 - s) / 31
    if s <= 165:
        return 0.0
    if s <= 240:
        return 4 * (s - 165) / 75
    return 4 + 16 * (s - 240) / 90 if s <= LONG else 20 + (s - LONG) / 6


def tail_cost(s):
    """What s seconds of commercials before the top of the hour cost, the news following."""
    if s <= 125:
        return 0.0
    return 4 * (s - 125) / 115 if s <= 240 else 4 + (s - 240) / 15


def stretch_cost(s, music=False):
    """What s seconds of a show without a break cost: too short to settle into, or longer than a station would go."""
    least, most = (300, 1080) if music else (300, 1260)
    if s < least:
        return 3 + 5 * (1 - s / least) + (8 if s < BRIEF else 0)
    if s <= most:
        return 0.0
    return (s - most) / 60 if s <= most + 600 else 10 + (s - most - 600) / 30


class Mark:
    """A time the station's own news is due: the top of the hour (hold: from it to the show's sound), or a newscast at
    another time (news), whose break may start a little before it or after."""

    def __init__(self, t, hold=TOP, news=False):
        self.t, self.hold, self.news = t, hold, news

    def back(self, stop):
        """When the show's sound comes back, where it stopped at stop."""
        return max(self.t, math.ceil(stop)) + self.hold if self.news else self.t + self.hold

    def __repr__(self):
        return f'Mark({self.t}, {self.hold}{", news" if self.news else ""})'


def secs(x):
    return x['b'] - x['a']


class Sums:
    """Running totals over a list of atoms: seconds, and what its unbroken joins take and cost."""

    def __init__(self, atoms, music=False):
        self.atoms, self.music = atoms, music
        self.D, self.G, self.U = [0.0], [0], [0.0]  # to atom n: its seconds; to the boundary after atom n: joins, their cost
        for x in atoms:
            self.D.append(self.D[-1] + secs(x))
            self.G.append(self.G[-1] + (JOIN if x['hard'] else 0))
            self.U.append(self.U[-1] + (x.get('keep', 0) if x['hard'] else 0))
        self.ways, self.to = {}, {}

    def length(self, p, q):
        """Seconds of atoms p to q - 1 played with no break, the liner between those that can't run on."""
        return self.D[q] - self.D[p] + self.G[q - 1] - self.G[p]

    def runs(self, q):
        """What playing atoms p to q - 1 with no break costs, for each p below q."""
        if q not in self.to:
            self.to[q] = [stretch_cost(self.length(p, q), self.music) + self.U[q - 1] - self.U[p] for p in range(q)]
        return self.to[q]

    def least(self, i, most):
        """From atom i, the least cost of each way to play on to atom q with k breaks between, up to `most` seconds of
        sound: {q: [(cost, seconds of sound and joins, the atoms the breaks come before), ...] by k}."""
        if i in self.ways and self.ways[i][0] >= most:
            return self.ways[i][1]
        n, best, q = len(self.atoms), {}, i + 1
        went = [[] for _ in range(MOST)]  # by the breaks so far: the least cost to each atom from i + 1, and of a break before it
        while q <= n and self.D[q] - self.D[i] <= most:
            on = self.runs(q)
            row = [(on[i], self.length(i, q), ())]
            for so_far in went:
                ways = list(map(add, so_far, on[i + 1:q]))
                c = min(ways, default=math.inf)
                if c == math.inf:
                    break
                p = ways.index(c) + i + 1
                _, s, at = best[p][len(row) - 1]
                row.append((c, s + self.length(p, q), (*at, p)))
            best[q] = row
            for k, so_far in enumerate(went):
                so_far.append(row[k][0] + self.atoms[q - 1]['q'] if k < len(row) else math.inf)
            q += 1
        self.ways[i] = (most, best)
        return best


def share(free, k, tail, music=False):
    """free seconds shared among k breaks and what's left before the mark (tail, whether there may be any): (cost, a
    break's seconds, the tail's). None where there's not enough for the breaks. music: an hour of records, which has more
    of them to play, so every minute of break costs a little."""
    if music:
        got = share(free, k, tail)
        return got and (got[0] + free / 60 * AIR, *got[1:])
    if k == 0:
        return (tail_cost(free), 0, free)
    best = None
    for te in ((0, 30, 60, 90, 120, 180, 240) if tail else (0,)):
        b = (free - te) / k
        if b < JOIN + 1:
            break
        c = k * break_cost(b) + tail_cost(te)
        if best is None or c < best[0] - 1e-9:
            best = (c, b, te)
    return best


def lay(atoms, t0, marks, end, whole=True, music=False, loose=False, keep=50):
    """Atoms laid out from t0, when the first may sound, around the marks to the block's end (a time no sound passes):
    (cost, [(first atom, the atom after its last, when its sound starts), ...], atoms used), a line for each stretch
    between breaks. whole: all of them must play; else as many as fit, the rest left for later. loose: the block after
    this one starts when it ends, so it need not fill its time. None where they can't be laid."""
    sums = Sums(atoms, music)
    states = {(0, t0): (0.0, ())}
    stops = [*marks, None]
    for m in stops:
        out = {}
        for (i, t), (cost, trail) in states.items():
            if i >= len(atoms):  # everything has played: the rest of the block is fill, for the caller to mind
                if out.get((i, t), (1e9,))[0] > cost:
                    out[i, t] = (cost, trail)
                continue
            last = end if m is None else m.t + LATE if m.news else m.t - TAIL
            room = last - t
            if room <= 0:
                if out.get((i, t), (1e9,))[0] > cost:  # the mark passed in the break before
                    out[i, t] = (cost, trail)
                continue
            if m is not None:  # nothing before the mark: the break runs on to it
                back = m.back(max(t - JOIN, m.t if m.news else 0))
                c = cost + tail_cost(room) + 6
                if out.get((i, back), (1e9,))[0] > c:
                    out[i, back] = (c, trail)
            for q, row in sums.least(i, room).items():
                if m is None and whole and q < len(atoms):
                    continue
                at_end = atoms[q - 1]['q'] if q < len(atoms) else 0
                for k, (c0, s, at) in enumerate(row):
                    free = room - s
                    if free < 0:
                        continue
                    if m is not None and m.news:
                        # the break may start from EARLY before the newscast to LATE after: about two minutes to each break before it
                        b = min(130, free / k) if k else 0
                        stop = t + s + k * b
                        if stop < m.t - EARLY:
                            b = (m.t - EARLY - t - s) / k if k else 0
                            stop = t + s + k * b
                        wait = max(0, m.t - stop)
                        if k and b < JOIN + 1:
                            continue
                        c = (k * break_cost(b) if k else 0) + tail_cost(wait) + (0 if stop >= m.t - EARLY else 6)
                    else:
                        got = share(min(free, 90 * k) if loose and m is None else free, k, True, music)
                        if not got:
                            continue
                        c, b, tail = got
                        if loose and m is None:
                            tail = free - k * b
                        stop = last - tail
                    c += cost + c0 + (at_end if m is not None or not whole else 0)
                    key = (q, m.back(stop) if m is not None else 0)
                    if out.get(key, (1e9,))[0] > c:
                        out[key] = (c, (*trail, (i, q, at, t, b)))
        if not out:
            return None
        states = dict(sorted(out.items(), key=lambda kv: kv[1][0])[:keep])
    done = [(c, trail, i) for (i, _), (c, trail) in states.items() if not whole or i >= len(atoms)]
    if not done:
        return None
    cost, trail, used = min(done, key=lambda x: x[0])
    return cost, place(atoms, trail), used


def place(atoms, trail):
    """The stretches a layout settled on, their times to the second: each trail step's atoms from its start, unbroken
    joins the liner's length, and its breaks sharing what the step's end leaves, every stretch's length rounded up to a
    whole second (as the engine plays it), so the last still ends when it should."""
    out = []
    for i, q, at, t, b in trail:
        t, cuts = math.ceil(t), [i, *at, q]
        runs = [[(u, v, math.ceil(atoms[v - 1]['b'] - atoms[u]['a'])) for u, v in pieces(atoms, p, r)] for p, r in zip(cuts, cuts[1:], strict=False)]
        sound = sum(d for run in runs for _, _, d in run) + JOIN * sum(len(run) - 1 for run in runs)
        true = sum(secs(x) for x in atoms[i:q]) + JOIN * sum(len(run) - 1 for run in runs)
        k = len(runs) - 1
        free = math.floor(true + k * b) - sound if k else 0  # what its breaks have between them
        for n, run in enumerate(runs):
            if n:
                t += free * n // k - free * (n - 1) // k
            for m, (u, v, d) in enumerate(run):
                t += JOIN if m else 0
                out.append((u, v, t))
                t += d
    return out


def parts(atoms):
    """An episode's atoms, by the recording they're from."""
    return [[x for x in atoms if x['x'] == k] for k in dict.fromkeys(x['x'] for x in atoms)]


def pieces(atoms, p, r):
    """Atoms p to r - 1 as the stretches of sound they make: one goes straight on into the next, or it can't."""
    out, u = [], p
    for n in range(p, r):
        if n == r - 1 or atoms[n]['hard']:
            out.append((u, n + 1))
            u = n + 1
    return out


def live(atoms, own, marks, start, end):
    """A tape that gives the time, kept to its own clock: own(atom) is when its first second was on the air there. Each
    stretch between its own breaks starts when it did, or as soon after as KOTW's own news lets it, and the lateness goes
    in its next breaks; under a minute sooner, where waiting for it would leave a break too short to be one. It stops for
    a mark at the best place near it, or waits until after it where that would be almost at once, or in a few minutes at a
    poor one. The same lines as lay()'s, and the seconds late at its end."""
    out, t, n = [], start, 0
    marks = [m for m in marks if m.t + (m.hold if not m.news else 0) > start]
    while n < len(atoms) and t < end:
        # the stretch of sound from atom n: up to its own next break
        m = n
        while m < len(atoms) - 1 and not atoms[m]['hard']:
            m += 1
        due = max(math.ceil(own(atoms[n])), t)
        while marks and due >= marks[0].t + (0 if marks[0].news else -TAIL):
            k = marks.pop(0)  # the break the tape was in holds it: the news first
            due = max(due, k.back(max(t - JOIN, k.t if k.news else 0)))
        if out and JOIN < due - t + JOIN < SHORT:
            due = t
        if due >= end:
            break
        stop = due + sum(map(secs, atoms[n:m + 1]))
        k = marks[0] if marks else None
        limit = min(end, k.t + LATE if k and k.news else k.t - TAIL if k else end)
        if stop <= (min(end, k.t - EARLY) if k and k.news else limit):  # it ends before the next mark
            if stop - due >= BRIEF or limit - stop > AHEAD:  # else a few words between the liner and the news
                out.append((n, m + 1, due))
                t = math.ceil(stop) + JOIN
            n = m + 1
            continue
        # the places it may stop near the mark: the best of them, as near it as they come
        best, w = None, due
        for x in range(n, m + 1):
            w += secs(atoms[x])
            if w > limit:
                break
            near = abs(w - k.t) / 60 if k and k.news else (limit - w) / 30
            c = (atoms[x]['q'] if x < m else 0) + near + (8 if k and k.news and w < k.t - EARLY else 0)
            if best is None or c <= best[0]:
                best = (c, x, w)
        # nowhere to stop, no sooner on than off, or a few minutes of it with only a poor place: it's left for after the mark
        if best is None or best[2] - due < max(AHEAD, 60 * (atoms[best[1]]['q'] - 1) if best[1] < m else 0):
            if not k:
                break
            t = marks.pop(0).back(due)
            continue
        out.append((n, best[1] + 1, due))
        n, t = best[1] + 1, math.ceil(best[2]) + JOIN
        if k and (not k.news or best[2] >= k.t - EARLY):
            marks.pop(0)
            t = k.back(best[2])
    return out, t
