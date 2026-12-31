// Which kana comes next. One that was just answered waits some turns, longer each time it is right, and
// meanwhile others come: ones being learned, new ones, and now and then a learned one.
const ACTIVE = 10; // being learned at the same time
const WAIT = [3, 5, 9, 18]; // turns before it comes back: missed, right once, twice, more

export class Order {
  turn = 0;
  last = null;
  next = new Map();

  answered(kana, streak) {
    this.next.set(kana, this.turn + WAIT[Math.min(streak, WAIT.length - 1)] + Math.floor(Math.random() * 3));
  }

  // `all` in teaching order; `stats` has {streak, at} of those practised before; `learned` says so of one.
  pick(all, stats, learned) {
    this.turn++;
    const ready = c => c !== this.last && (this.next.get(c) || 0) <= this.turn;
    const active = all.filter(c => stats[c] && !learned(c)), fresh = all.filter(c => !stats[c] && ready(c)).slice(0, 5);
    const learning = active.filter(ready);
    // Of the learned ones, those not seen for the longest.
    const old = all.filter(c => learned(c) && ready(c)).sort((a, b) => (stats[a].at < stats[b].at ? -1 : 1));
    const known = old.slice(0, Math.max(5, Math.ceil(old.length / 2)));
    const chance = Math.random(), more = active.length < ACTIVE ? fresh : [];
    const wanted = chance < 0.5 ? [learning, more, known] : chance < 0.75 ? [more, learning, known] : [known, learning, more];
    const from = [...wanted, fresh].find(some => some.length);
    // So few are chosen that all of them wait: the one that has waited the most.
    const soonest = all.filter(c => c !== this.last || all.length === 1).sort((a, b) => (this.next.get(a) || 0) - (this.next.get(b) || 0))[0];
    return this.last = from ? from[Math.floor(Math.random() * from.length)] : soonest;
  }
}
