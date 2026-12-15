export function usernameError(value: string, registration = false): string {
  const username = value.trim();
  if (!username) return 'Enter your username.';
  if (registration && !/^[A-Za-z0-9][A-Za-z0-9._-]{2,49}$/.test(username)) {
    return 'Choose a username with 3–50 letters, numbers, dots, underscores or hyphens, starting with a letter or number.';
  }
  if (username.length > 254 || /[\s\x00-\x1f]/.test(username)) return 'Enter a username without spaces, up to 254 characters.';
  return '';
}

export function authPayload(fields: Record<string, FormDataEntryValue>, registration: boolean): Record<string, FormDataEntryValue> {
  // Keep existing email-based accounts usable during a frontend-first deployment.
  return registration ? fields : {email: fields.username, password: fields.password};
}
