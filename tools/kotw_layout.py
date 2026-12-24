# SPDX-License-Identifier: MPL-2.0
"""KOTW's hour, laid out: where each recording stops for the station's news, weather and commercials, and when it goes on.

Matt's calls of 11 Dec 2026: every hour NND News Radio, at least a minute of commercials and a minute of weather, "then
adding commercials and fillers as necessary so the programming fits within hour-long blocks". And his marks on KOTW's
first clips (23 Dec 2026): a show is never stopped in the middle of a segment. So a show stops where its own breaks were
(tools/kotw_points.py), and one of records between two songs too; a show with none of those plays through; and the breaks
take what an hour's programs leave, shared out among them.

Times are whole seconds, counted from wherever the caller counts them (tools/kotw_week.py: from the day's midnight,
Central). What a day plays is a list of atoms, in order: a stretch of a recording between two places it may stop,
  {'a', 'b'}    from and to, seconds into its file; x, which recording it's from (any key: the next atom goes straight on
                from this one only where x is the same and its a is this one's b);
  {'q'}         what a break after it costs: 0 its own break, or a program's end; a little between two songs;
  {'last'}      whether it can only be left there: a song's end whose host comes back talking of it, so the show may stop
                there, but goes on, if it does, only from the next place that isn't one (no break goes there: its q is
                infinite);
  {'hard'}      whether the sound can't run on into the next atom (its own break cut out, a file's or a program's end):
                without a break there, the station's liner goes between;
  {'keep'}      what leaving it with the liner alone costs.
lay() places them between marks, the times the station's own news is due: the least cost over the whole stretch of day,
by dynamic programming. live() keeps a tape that gives the time near its own clock.
"""
import functools
import math
from operator import add

LEAD, LINER = 2, 12  # seconds a piece loads before it sounds, and the liner before a show comes back (src/engine)
JOIN = LEAD + LINER  # the least there can be between two pieces
HOURLY = 1 + 12 + LINER + LEAD  # what the top of the hour takes out of a ball game: the legal ID and the liner, a second lost before them
TAIL = 3  # the least a piece ends before a top of the hour (its length on the air is a whole number of seconds, rounded up)
TOP, TOP_NEWS, NEWS = 305, 485, 200  # from the top of the hour to a show's sound: the news, commercials and the weather (of 290 to 330, the length that leaves its commercials the least dead air); with KOTW News too; and what KOTW News takes in a break of its own
EARLY, LATE = 120, 470  # how long before a newscast's time its break may start, and after: the show's own break nearest it (src/engine's NEWS_LATE, 480)
SHORT, LONG = 44, 330  # a break worth stopping for, and the longest there should be
MOST = 6  # breaks between two marks, at most
BRIEF, AHEAD = 60, 90  # a stretch of a show shorter than this between two breaks is hardly there; nor is what a tape on its own clock has before a newscast
BREAK, REST = 100, 300  # seconds of the break between two shows of records; and what's left of one, at least, to go on with it from further in
AIR, HOLE = 0.5, 8  # what a minute of break costs in an hour of records, and three times that past so many minutes
LEFT, SKIPS, UNPLAYED, PASSED = 8.0, 2.0, 0.1, 3.0  # what leaving a show of records for good costs, or going on from further into it; each minute of it that doesn't play; and passing one over for the next
ROOMY = 345  # seconds before the top of the hour that a feature goes into (tools/kotw_week.py, gaps()), after a break
MISSED = 60  # what it costs for a newscast to have no break near its time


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


def tail_cost(s, inside=False):
    """What s seconds of commercials before the station's news cost; or, where there's room, of a break and a feature,
    which can't go inside a show (inside)."""
    if s <= 125:
        return 0.0
    return 4 * (s - 125) / 115 if s <= 240 else 4 + (s - 240) / 15 if inside or s < ROOMY else 8 + (s - ROOMY) / 300


def news_cost(late):
    """What a newscast costs whose break starts `late` seconds after its time: nothing up to three minutes."""
    return max(0, late - 170) / 40


def stretch_cost(s, music=False):
    """What s seconds of a show without a break cost: too short to settle into, or longer than a station would go; records
    go on longer than talk does."""
    least, most = (300, 1080) if music else (300, 1260)
    if s < least:
        return 3 + 5 * (1 - s / least) + (8 if s < BRIEF else 0)
    if s <= most:
        return 0.0
    return (s - most) / 60 if s <= most + 600 else 10 + (s - most - 600) / (300 if music else 30)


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


def same(x, y):
    """Whether two atoms are of one show's episode."""
    return x['ep'] is y['ep'] if 'ep' in x else x['x'] == y['x']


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


def air_cost(s):
    """What s seconds without a record cost, in an hour of them."""
    return AIR * (s / 60 + 2 * max(0, s / 60 - HOLE))


def none_cost(s, music=False):
    """What s seconds up to a mark cost with nothing in them."""
    return tail_cost(s) + 6 + (air_cost(s) if music else 0)


@functools.lru_cache(maxsize=None)
def share(free, k, tail, music=False):
    """free seconds shared among k breaks and what's left before the mark (tail, whether there may be any): (cost, a
    break's seconds, the tail's). None where there's not enough for the breaks. music: an hour of records, which has more
    of them to play, so every minute of break costs a little."""
    if music:
        got = share(free, k, tail)
        return got and (got[0] + air_cost(free), *got[1:])
    if k == 0:
        return (tail_cost(free), 0, free)
    best = None
    for te in sorted({0, 30, 60, 90, 120, 180, 240, *(free - b * k for b in (90, 120, 150) if free - b * k >= ROOMY)}) if tail else (0,):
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
    between breaks. whole: all of them must play; else as many as fit, the rest left for later. music: they're records,
    which are to fill the block, as many as fit: a show may be passed over for the next, or left at a song's end, and after
    a break it goes on from further in, or the next begins. loose: the block after this one starts when it ends, so it need not fill its time.
    None where they can't be laid."""
    whole, sums, n = whole and not music, Sums(atoms, music), len(atoms)
    after, on = [n] * (n + 2), [()] * (n + 1)  # the next show's first atom, from each (its own, for a show's first); and the next few this show can go on from
    for k in range(n - 1, 0, -1):
        mine = same(atoms[k], atoms[k - 1])
        after[k] = after[k + 1] if mine else k
        on[k] = () if not mine or sums.D[after[k]] - sums.D[k] < REST else on[k + 1] if atoms[k - 1].get('last') else (k, *on[k + 1][:2])

    def put(where, key, cost, trail):
        if where.get(key, (1e9,))[0] > cost:
            where[key] = (cost, trail)

    states = {(0, t0): (0.0, ())}
    for m in [*marks, None]:
        out, last = {}, end if m is None else m.t + LATE if m.news else m.t - TAIL
        while states:
            i = min(i for i, _ in states)
            now = {k: states.pop(k) for k in [k for k in states if k[0] == i]}
            for (_, t), (cost, trail) in sorted(now.items(), key=lambda kv: kv[1][0])[:10 if music else keep]:
                room = last - t
                if i >= n and not music or room <= 0:  # everything has played, and the rest is for the caller to fill; or the mark passed in the break before
                    put(out, (i, t), cost, trail)
                    continue
                if m is not None or music:  # nothing before the mark: the break runs on to it
                    put(out, (i, m.back(max(t - JOIN, m.t if m.news else 0)) if m is not None else 0), cost + none_cost(room, music), trail)
                if i >= n:
                    continue
                if music and after[i + 1] < n and (i == 0 or not same(atoms[i], atoms[i - 1])):
                    put(states, (after[i + 1], t), cost + PASSED, trail)
                for q, row in sums.least(i, room).items():
                    if m is None and whole and q < n:
                        continue
                    leaves, goes_on = q < n and atoms[q - 1].get('last'), q == n or same(atoms[q - 1], atoms[q])
                    if leaves and whole:
                        continue
                    ways = [(q, atoms[q - 1]['q'] if q < n else 0)]  # where the sound goes on from, and what that costs
                    if leaves:
                        ways = [(z, c + UNPLAYED * (sums.D[z] - sums.D[q]) / 60) for z, c in ((after[q], LEFT), *((z, SKIPS) for z in on[q]))]
                    if music and q < n and (leaves or not goes_on):  # it does so after a break, or the next show, or the one after that
                        c, s, at, k = min((c0 + AIR * BREAK / 60 * (k + 1), s, at, k + 1) for k, (c0, s, at) in enumerate(row))
                        for then, at_end in ways if room - s > BREAK * k + BRIEF else ():
                            put(states, (then, math.ceil(t + s + BREAK * k)), cost + c + at_end, (*trail, (i, q, at, t, BREAK)))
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
                            c = (k * break_cost(b) if k else 0) + tail_cost(wait, 0 < q < n and same(atoms[q - 1], atoms[q])) + news_cost(stop - m.t) + (0 if stop >= m.t - EARLY else 6)
                        else:
                            got = share(min(free, 90 * k) if loose and m is None else math.floor(free) if music else free, k, True, music)
                            if not got:
                                continue
                            c, b, tail = got
                            if loose and m is None:
                                tail = free - k * b
                            stop = last - tail
                        for then, at_end in ways:
                            put(out, (then, m.back(stop) if m is not None else 0), cost + c0 + c + (at_end if m is not None or not whole else 0), (*trail, (i, q, at, t, b)))
        if not out:
            return None
        states = dict(sorted(out.items(), key=lambda kv: kv[1][0])[:keep])
    done = [(c, trail, i) for (i, _), (c, trail) in states.items() if not whole or i >= n]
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


def wait_cost(s):
    """What s seconds with nothing of a tape cost: a break, or, where it's longer than one, a feature's room."""
    return break_cost(s) if s <= LONG else 6 + (s - LONG) / 120


def off_cost(s):
    """What a stretch of a tape costs that starts s seconds after its own time there (before it, under 0): its hosts give the
    time, and a minute or two out is what a listener's own clock may be."""
    m = abs(s) / 60
    return 0.2 * m if m <= 2 else 0.4 + 1.5 * (m - 2) if s > 0 and m <= 8 else 9.4 + 12 * (m - 8) if s > 0 else 0.4 + 4 * (m - 2)


def segments(atoms):
    """What a tape played between two places it may stop and go on from, as (first atom, the atom after its last)."""
    ends = [n + 1 for n, x in enumerate(atoms) if n == len(atoms) - 1 or not x.get('last')]
    return list(zip([0, *ends], ends, strict=False))


def live(atoms, own, marks, start, end, keep=150):
    """A tape that gives the time, near its own clock: own(atom) is when its first second was on the air there. Each of its
    segments() plays whole, as near its own time as the station's news lets it, or is left out, or is left at a song's
    end where it can be; the least cost of all that, over the tape. Of the station's newscasts, each goes in a break that
    starts before its time or soon after, and lasts it out. The same lines as lay()'s, and when the last is over."""
    tops, news = [m for m in marks if not m.news], [m for m in marks if m.news]
    states = {(start, frozenset(), False): (0.0, ())}  # when the last sound was over, the newscasts there have been, and whether it can run on into the next atom: the cost, the lines

    def gap(over, t, first=False, last=False):
        """What the time from over to t costs, its tops of the hour holding their news; None where they can't. first, last:
        it's before the tape's first sound, or after its last, up to the block's end."""
        c, u = 0.0, over
        for m in tops:
            if over <= m.t - TAIL and t > m.t:
                if t < m.t + m.hold:
                    return None
                c, u = c + min(tail_cost(m.t - u), wait_cost(m.t - u)), m.t + m.hold
        rest = t - u
        if last:
            return c + min(tail_cost(rest), wait_cost(rest))
        return c + (0.0 if rest <= 20 and u != over else wait_cost(rest) if rest >= SHORT or not first else 0.0)

    for i, z in segments(atoms):
        size, due = sum(map(secs, atoms[i:z])), own(atoms[i])
        if due + size <= start - 480 or due >= end:
            continue
        ways, out = [q for q in range(i + 1, z + 1) if q == z or atoms[q - 1].get('last')], {}

        def put(key, cost, lines, out=out):
            if key not in out or out[key][0] > cost:
                out[key] = (cost, lines)

        for (over, had, on), (cost, lines) in states.items():
            put((over, had, False), cost + (0 if due + size < start or size < BRIEF else size / 60), lines)  # left out
            first = over + (JOIN if lines else 0)
            for q in ways:
                d = sum(map(secs, atoms[i:q]))
                lost = LEFT + (size - d) / 60 if q < z else 0
                for t in {first, *(math.ceil(due + 30 * k) for k in range(-6, 21)), *(m.t + m.hold for m in tops), *(math.floor(m.t - TAIL - d) for m in tops), math.floor(end - d), *([over] if on else [])}:
                    stop, goes_on = math.ceil(t + d), on and t == over
                    if (t < first and not goes_on) or stop > end or any(t < m.t + m.hold and stop > m.t - TAIL for m in tops):
                        continue
                    c = 0.0 if goes_on else gap(over, t, not lines)
                    if c is None:
                        continue
                    new = {k: over - m.t for k, m in enumerate(news) if not goes_on and k not in had and over <= m.t + LATE and t >= m.back(over)}
                    c += (3 if d < BRIEF and not goes_on else 0) + sum(MISSED for k, m in enumerate(news) if k not in had and k not in new and over <= m.t + LATE < stop)
                    then = (*lines[:-1], (lines[-1][0], q, lines[-1][2])) if goes_on else (*lines, (i, q, t))
                    put((stop, had.union(new), q == z and not atoms[z - 1]['hard']), cost + c + off_cost(t - due) + lost + sum(map(news_cost, new.values())), then)
        states = dict(sorted(out.items(), key=lambda kv: kv[1][0] + wait_cost(max(0, min(end, due + size) - kv[0][0])) / 2)[:keep])

    def total(state):
        (over, *_), (cost, _) = state
        return cost + (gap(over, end, last=True) or 0)

    (over, *_), (_, lines) = min(states.items(), key=total)
    return list(lines), over
