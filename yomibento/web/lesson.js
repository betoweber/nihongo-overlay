// What a beginner meets next in かな: every letter with its sound before it is asked, one row after the
// other, and between them short words made of the letters that are known.
const UNSURE = 2; // letters shown and not right yet, at the same time
const LEARNING = 4; // and those on the way
const TURNS = 7; // questions between two words, once the words right after a row are over

export class Lesson {
  shown = new Set();
  read = []; // the words that were asked, the latest last
  row = null; // the one just learned
  soon = 0; // words still to come right after it
  turns = 0;

  // `rows` are the chosen ones as lists of letters, in teaching order; `words` what can be asked, as [.., kana, ..]
  constructor(order) { this.order = order; }

  met(c, stats) { return this.shown.has(c) || !!stats[c]; }

  next(rows, stats, learned, words) {
    const all = rows.flat(), met = all.filter(c => this.met(c, stats)), at = rows.findIndex(r => r.some(c => !this.met(c, stats))), fresh = rows[at];
    if (this.row) {
      const row = this.row;
      this.row = null;
      this.soon = 2;
      this.after = row;
      return { kind: "done", row, then: fresh || null };
    }
    if (this.soon > 0 || this.turns >= TURNS) {
      const word = this.word(all.filter(learned), words);
      this.soon = word ? this.soon - 1 : 0;
      this.turns = 0;
      if (word) return { kind: "word", word, row: this.after || rows[0] };
    }
    // A row begins when the one before it is learned.
    if (fresh && (fresh.some(c => this.met(c, stats)) || !at || rows[at - 1].every(learned))) {
      const unsure = met.filter(c => !stats[c]?.streak).length, learning = met.filter(c => !learned(c)).length;
      if (unsure < UNSURE && learning < LEARNING) {
        const kana = fresh.find(c => !this.met(c, stats));
        this.shown.add(kana);
        this.order.last = kana; // another one is asked first, if there is one
        return { kind: "teach", kana };
      }
    }
    this.turns++;
    return { kind: "ask", kana: this.order.pick(met, stats, learned) };
  }

  // The one asked the longest ago or never, rather with a letter of the row that was just learned.
  word(known, words) {
    const can = words.filter(w => w[1].length > 1 && [...w[1]].every(c => known.includes(c) || c === "ー"));
    const order = new Map(can.map(w => [w, this.read.indexOf(w) + 1 + (this.after?.some(c => w[1].includes(c)) ? 0 : 0.5) + Math.random() * 0.4]));
    const found = can.sort((a, b) => order.get(a) - order.get(b))[0];
    if (!found || found === this.read.at(-1)) return null;
    this.read = [...this.read.filter(w => w !== found), found];
    return found;
  }

  // After an answer: whether this letter was the last of its row to be learned.
  answered(kana, rows, learned) {
    const row = rows.find(r => r.includes(kana));
    if (row?.every(learned)) this.row = row;
  }

  // A word that was wrong comes again before the others.
  missed(word) { this.read = this.read.filter(w => w !== word); }
}

export const rowOf = (kana, rows) => rows.find(r => r.includes(kana)) || [kana];
