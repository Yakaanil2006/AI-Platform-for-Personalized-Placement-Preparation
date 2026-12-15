import type {ReactNode} from 'react';
import {fencedCodeContent} from './codeBlocks';

const headings = 'Task|Question|Context|What to cover|Example\\s*\\d*|Worked example|Constraints|Follow-up|Input|Output|Explanation|Approach|Key idea|Algorithm|Time complexity|Space complexity|Complexity|Conclusion|Demo answer outline';
const headingLine = new RegExp(`^(${headings}):$`, 'i');

export function StructuredContent({text, className = ''}: {text: string; className?: string}) {
  const blocks: ReactNode[] = [];
  function inline(value: string) {
    return value.split(/(`[^`]+`)/g).map((part, index) => part.startsWith('`') && part.endsWith('`')
      ? <code key={index}>{part.slice(1, -1)}</code> : part);
  }
  // Format headings in older single-paragraph prompts as well as new sectioned text.
  // Never alter line breaks, indentation, or punctuation inside fenced code.
  for (const chunk of text.replace(/\r\n/g, '\n').split(/(```[\s\S]*?(?:```|$))/g)) {
    if (chunk.startsWith('```')) {
      const code = fencedCodeContent(chunk);
      blocks.push(code.trim()
        ? <pre key={blocks.length}><code>{code}</code></pre>
        : <p className="muted" key={blocks.length}>No code was included in this saved example.</p>);
      continue;
    }
    const normalized = chunk.replace(/\*\*([^*]+)\*\*/g, '$1')
      .replace(new RegExp(`\\b(${headings})\\s*:`, 'gi'), '\n\n$1:\n');
    let list: string[] = [];
    let ordered = false;
    const flushList = () => {
      if (!list.length) return;
      const items = list.map((line, index) => <li key={index}>{inline(line)}</li>);
      blocks.push(ordered ? <ol key={blocks.length}>{items}</ol> : <ul key={blocks.length}>{items}</ul>);
      list = [];
    };
    for (const line of normalized.split('\n').map(line => line.trim()).filter(Boolean)) {
      const bullet = line.match(/^([-*]|\d+[.)])\s+(.+)/);
      if (bullet) {
        const nextOrdered = /^\d/.test(bullet[1]);
        if (list.length && ordered !== nextOrdered) flushList();
        ordered = nextOrdered;
        list.push(bullet[2]);
      } else {
        flushList();
        blocks.push(headingLine.test(line) ? <h4 key={blocks.length}>{line.slice(0, -1)}</h4>
          : <p key={blocks.length}>{inline(line.replace(/^#{1,6}\s+/, ''))}</p>);
      }
    }
    flushList();
  }
  return <div className={'structured-content ' + className}>{blocks}</div>;
}
