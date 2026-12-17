export interface Segment {
  start: number;
  text: string;
  highlighted: boolean;
}

/** Splits text around the first occurrence of quote. Built from slices, never HTML. */
export function highlight(text: string, quote: string): Segment[] {
  const needle = quote.trim();
  const at = needle ? text.indexOf(needle) : -1;
  if (at < 0) return [{ start: 0, text, highlighted: false }];
  const end = at + needle.length;
  return [
    { start: 0, text: text.slice(0, at), highlighted: false },
    { start: at, text: text.slice(at, end), highlighted: true },
    { start: end, text: text.slice(end), highlighted: false },
  ].filter((segment) => segment.text.length > 0);
}

export type AnswerPart =
  | { kind: "text"; start: number; text: string }
  | { kind: "cite"; start: number; number: number };

/** Splits answer text into plain text and [n] citation markers. */
export function answerParts(text: string): AnswerPart[] {
  const parts: AnswerPart[] = [];
  let last = 0;
  for (const match of text.matchAll(/\[(\d+)\]/g)) {
    if (match.index > last) {
      parts.push({ kind: "text", start: last, text: text.slice(last, match.index) });
    }
    parts.push({ kind: "cite", start: match.index, number: Number(match[1]) });
    last = match.index + match[0].length;
  }
  if (last < text.length)
    parts.push({ kind: "text", start: last, text: text.slice(last) });
  return parts;
}
