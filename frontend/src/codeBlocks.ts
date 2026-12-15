/** Strip fence markers without discarding single-line examples. */
export function fencedCodeContent(block: string): string {
  let content = block.startsWith('```') ? block.slice(3) : block;
  if (content.endsWith('```')) content = content.slice(0, -3);
  // A language label must occupy its own opening line. A single-line code
  // body must never be consumed by the optional language-label expression.
  content = content.replace(/^[ \t]*[A-Za-z0-9_+.#-]+[ \t]*\r?\n/, '');
  return content.replace(/^\r?\n/, '').trimEnd();
}
