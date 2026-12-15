import test from 'node:test';
import assert from 'node:assert/strict';
import {authPayload, usernameError} from '../src/usernameValidation.ts';

test('registration accepts supported usernames and rejects email-shaped names', () => {
  for (const value of ['anil2006', 'Yaka.Anil_2006', 'student-01', '  student01  ']) assert.equal(usernameError(value, true), '');
  for (const value of ['ab', 'bad name', '@first', 'admin@example.com', 'a'.repeat(51)]) assert.notEqual(usernameError(value, true), '');
});

test('sign-in accepts existing administrator email and normal usernames', () => {
  assert.equal(usernameError('admin@example.com'), '');
  assert.equal(usernameError('anil2006'), '');
  assert.equal(usernameError(''), 'Enter your username.');
  assert.notEqual(usernameError('bad name'), '');
});

test('sign-in preserves the legacy request field for a frontend-first rollout', () => {
  assert.deepEqual(authPayload({username: 'admin@example.com', password: 'test-password'}, false),
    {email: 'admin@example.com', password: 'test-password'});
  const registration = {username: 'student01', password: 'test-password', name: 'Student', role: 'student'};
  assert.deepEqual(authPayload(registration, true), registration);
});
