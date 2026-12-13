// Script match (task 6): compare what was heard with the written script, word by word.
// Pure code. A difference that looks like a small mishearing (one letter off, low word confidence) is marked unsure,
// never reported as a fault, so the user can listen at that time.
import type { TWord } from "./transcript.js";

export interface HeardWord extends TWord { prob?: number }
export interface Diff {
  type: "missing" | "extra" | "changed";
  scriptWord?: string;
  heardWord?: string;
  at: number;            // seconds: where to listen
  end?: number;
  unsure: boolean;
  why?: string;
}
export interface Comparison { diffs: Diff[]; scriptWords: number; heardWords: number; matched: number }

const SMALL_SLIP = 0.34;     // edit distance / longer word: at most this is a likely mishearing
const LOW_PROB = 0.6;

export const norm = (w: string): string => w.toLowerCase().replace(/[’‘]/g, "'").replace(/[^a-z0-9']/g, "");

export function tokens(text: string): string[] {
  return text.split(/\s+/).map(norm).filter(Boolean);
}

export function editDistance(a: string, b: string): number {
  const d: number[] = Array.from({ length: b.length + 1 }, (_, j) => j);
  for (let i = 1; i <= a.length; i++) {
    let prev = d[0];
    d[0] = i;
    for (let j = 1; j <= b.length; j++) {
      const tmp = d[j];
      d[j] = Math.min(d[j] + 1, d[j - 1] + 1, prev + (a[i - 1] === b[j - 1] ? 0 : 1));
      prev = tmp;
    }
  }
  return d[b.length];
}

export function compareToScript(script: string, heard: HeardWord[]): Comparison {
  const S = tokens(script);
  const H = heard.map((w) => ({ ...w, n: norm(w.text) })).filter((w) => w.n);
  const n = S.length, m = H.length;
  // cost[i][j]: best cost to align the first i script words with the first j heard words
  const cost: number[][] = Array.from({ length: n + 1 }, () => new Array(m + 1).fill(0));
  for (let i = 1; i <= n; i++) cost[i][0] = i;
  for (let j = 1; j <= m; j++) cost[0][j] = j;
  for (let i = 1; i <= n; i++) {
    for (let j = 1; j <= m; j++) {
      const sub = cost[i - 1][j - 1] + (S[i - 1] === H[j - 1].n ? 0 : 1);
      cost[i][j] = Math.min(sub, cost[i - 1][j] + 1, cost[i][j - 1] + 1);
    }
  }
  const diffs: Diff[] = [];
  let matched = 0;
  let i = n, j = m;
  const timeNear = (jj: number): number => (H[jj] ? H[jj].start : H[m - 1]?.end ?? 0);
  while (i > 0 || j > 0) {
    if (i > 0 && j > 0 && cost[i][j] === cost[i - 1][j - 1] + (S[i - 1] === H[j - 1].n ? 0 : 1)) {
      if (S[i - 1] === H[j - 1].n) matched++;
      else {
        const a = S[i - 1], b = H[j - 1];
        const ratio = editDistance(a, b.n) / Math.max(a.length, b.n.length);
        const slip = ratio <= SMALL_SLIP;
        const weak = b.prob !== undefined && b.prob < LOW_PROB;
        diffs.push({ type: "changed", scriptWord: a, heardWord: b.n, at: b.start, end: b.end, unsure: slip || weak,
          why: slip ? "one or two letters off, may be a mishearing" : weak ? "low word confidence" : undefined });
      }
      i--; j--;
    } else if (i > 0 && cost[i][j] === cost[i - 1][j] + 1) {
      diffs.push({ type: "missing", scriptWord: S[i - 1], at: timeNear(j), unsure: false });
      i--;
    } else {
      const b = H[j - 1];
      diffs.push({ type: "extra", heardWord: b.n, at: b.start, end: b.end, unsure: b.prob !== undefined && b.prob < LOW_PROB,
        why: b.prob !== undefined && b.prob < LOW_PROB ? "low word confidence" : undefined });
      j--;
    }
  }
  diffs.sort((x, y) => x.at - y.at);
  return { diffs, scriptWords: n, heardWords: m, matched };
}
