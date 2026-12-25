const drafts = new Map<string, string>();

export function getDraft(key: string) {
  return drafts.get(key) ?? "";
}

export function setDraft(key: string, text: string) {
  if (text) drafts.set(key, text);
  else drafts.delete(key);
}
