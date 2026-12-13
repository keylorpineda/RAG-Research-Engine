import { passageText } from './passage-text';

describe('passageText', () => {
  it('removes heading rules and literal markup and preserves paragraph and code layout', () => {
    expect(passageText('====\r\nHeading\r\n====\r\n\r\n \r\nUse ``x``::\r\n\r\n    print(x)')).toBe(
      'Heading\n\nUse x:\n\n    print(x)…',
    );
  });

  it('marks clipped edges and keeps punctuation inside the passage', () => {
    expect(passageText('él dijo: a::b.')).toBe('…él dijo: a::b.');
    expect(passageText('Starts here')).toBe('Starts here…');
    expect(passageText('A complete sentence!')).toBe('A complete sentence!');
    expect(passageText('---\n  ')).toBe('');
  });

  it('joins hard-wrapped prose but leaves indented code on its own lines', () => {
    expect(
      passageText(
        'A *native coroutine* is\nsee `Await Expression`_ below:\n\n    a = 1\n    b = 2.',
      ),
    ).toBe('A native coroutine is see Await Expression below:\n\n    a = 1\n    b = 2.');
  });
});
