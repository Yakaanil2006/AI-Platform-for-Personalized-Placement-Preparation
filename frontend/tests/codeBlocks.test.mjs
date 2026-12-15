import {test} from 'node:test';
import assert from 'node:assert/strict';
import {fencedCodeContent} from '../src/codeBlocks.ts';

test('single-line examples are retained instead of being stripped as language labels', () => {
  assert.equal(fencedCodeContent('```int main() { return 0; }```'), 'int main() { return 0; }');
  assert.equal(fencedCodeContent('```cpp int main() { return 0; }```'), 'cpp int main() { return 0; }');
});

test('multiline examples retain indentation and meaningful punctuation', () => {
  assert.equal(fencedCodeContent('```cpp\nclass Base {\n  virtual void run() = 0;\n};\n```'),
    'class Base {\n  virtual void run() = 0;\n};');
  assert.equal(fencedCodeContent('```\nSELECT COUNT(*) FROM users;\n```'), 'SELECT COUNT(*) FROM users;');
});

test('incomplete fences preserve their code and empty fences are identifiable', () => {
  assert.equal(fencedCodeContent('```cpp\nint main() {}'), 'int main() {}');
  assert.equal(fencedCodeContent('```\n```'), '');
});
