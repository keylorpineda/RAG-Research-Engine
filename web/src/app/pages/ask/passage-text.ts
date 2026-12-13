/** A line break inside a paragraph, where neither side is indented code. */
const SOFT_WRAP = /(?<=^\S[^\n]*[^\n:])\n(?=\S)/gm;

/** Removes reStructuredText markup while retaining the passage's words and layout. */
export function passageText(text: string): string {
  const clean = text
    .replace(/\r\n/g, '\n')
    .replace(/^[\t ]*([=~^#*-])\1{2,}[\t ]*(?:\n|$)/gm, '')
    .replace(/``([^`\n]+)``/g, '$1')
    .replace(/`([^`\n]+)`__?/g, '$1')
    .replace(/(?<![\w*])\*([^*\s](?:[^*\n]*[^*\s])?)\*(?![\w*])/g, '$1')
    .replace(/::(?=[\t ]*$)/gm, ':')
    .replace(/\n(?:[\t ]*\n)+/g, '\n\n')
    .trim()
    .replace(SOFT_WRAP, ' ');
  if (!clean) return '';
  const prefix = /^\p{Ll}/u.test(clean) ? '…' : '';
  const suffix = /[.!?…]["'”’)]*$/.test(clean) ? '' : '…';
  return prefix + clean + suffix;
}
