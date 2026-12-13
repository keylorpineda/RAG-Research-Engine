/**
 * Turns the model's answer into blocks the template renders without innerHTML: paragraphs and
 * lists made of text, `code`, **bold**, *italics* and [n] citations ([1, 2] and [1][2] both work).
 * Underscores are left alone: they are part of names like __post_init__.
 */

export type Inline =
  | { kind: 'text'; value: string }
  | { kind: 'code'; value: string }
  | { kind: 'strong'; value: string }
  | { kind: 'em'; value: string }
  | { kind: 'cite'; n: number };

export type Block =
  | { kind: 'p'; inlines: Inline[] }
  | { kind: 'ul' | 'ol'; items: Inline[][] }
  | { kind: 'pre'; code: string };

const INLINE =
  /```([^`\n]+)```|``([^`\n]+)``|`([^`]+)`|\*\*([^*]+)\*\*|\*([^*\s](?:[^*]*[^*\s])?)\*|\[(\d+(?:\s*,\s*\d+)*)\]/g;
const BULLET = /^\s*[-*•]\s+/;
const NUMBERED = /^\s*\d+[.)]\s+/;
const CITATIONS_ONLY = /^(?:\s*\[\d+(?:\s*,\s*\d+)*\])+\s*$/;

export function parseInline(text: string): Inline[] {
  const out: Inline[] = [];
  let last = 0;
  for (const match of text.matchAll(INLINE)) {
    const index = match.index ?? 0;
    if (index > last) out.push({ kind: 'text', value: text.slice(last, index) });
    const [, tripleCode, doubleCode, singleCode, strong, em, cites] = match;
    const code = tripleCode ?? doubleCode ?? singleCode;
    if (code !== undefined) out.push({ kind: 'code', value: code });
    else if (strong !== undefined) out.push({ kind: 'strong', value: strong });
    else if (em !== undefined) out.push({ kind: 'em', value: em });
    else for (const n of cites.split(',')) out.push({ kind: 'cite', n: Number(n.trim()) });
    last = index + match[0].length;
  }
  if (last < text.length) out.push({ kind: 'text', value: text.slice(last) });
  return out;
}

/** A line holding only citations belongs to the paragraph before it, not on its own. */
function addParagraph(blocks: Block[], text: string): void {
  const previous = blocks.at(-1);
  if (previous?.kind === 'p' && CITATIONS_ONLY.test(text)) {
    previous.inlines.push({ kind: 'text', value: ' ' }, ...parseInline(text.trim()));
    return;
  }
  blocks.push({ kind: 'p', inlines: parseInline(text) });
}

export function parseAnswer(answer: string): Block[] {
  const blocks: Block[] = [];
  // Consecutive plain lines join into one paragraph; consecutive list lines into one list.
  let paragraph: string[] = [];
  let list: Extract<Block, { kind: 'ul' | 'ol' }> | null = null;

  const close = () => {
    if (paragraph.length) addParagraph(blocks, paragraph.join(' '));
    if (list) blocks.push(list);
    paragraph = [];
    list = null;
  };

  const lines = answer.split(/\r?\n/);
  for (let i = 0; i < lines.length; i++) {
    let line = lines[i];
    if (/^\s*```[^\s`]*\s*$/.test(line)) {
      close();
      const code: string[] = [];
      i++;
      while (i < lines.length && !/^\s*```(?!`)/.test(lines[i])) {
        code.push(lines[i++]);
      }
      blocks.push({ kind: 'pre', code: code.join('\n') });
      line = lines[i]?.replace(/^\s*```/, '') ?? '';
    }
    if (!line.trim()) {
      close(); // a blank line ends the block
      continue;
    }
    const kind = BULLET.test(line) ? 'ul' : NUMBERED.test(line) ? 'ol' : null;
    if (!kind) {
      if (list) close();
      paragraph.push(line.trim());
      continue;
    }
    const current: Extract<Block, { kind: 'ul' | 'ol' }> | null = list;
    if (paragraph.length || current?.kind !== kind) close();
    const target: Extract<Block, { kind: 'ul' | 'ol' }> = list ?? { kind, items: [] };
    target.items.push(parseInline(line.replace(kind === 'ul' ? BULLET : NUMBERED, '')));
    list = target;
  }
  close();
  return blocks;
}
