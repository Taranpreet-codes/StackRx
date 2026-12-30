import { v4 as uuidv4 } from "uuid";

const STORAGE_KEY = "stackrx_session_id";
let memoryFallbackId: string | null = null;

export function getSessionId(): string {
  if (typeof window === "undefined") {
    return "";
  }
  try {
    const existing = window.localStorage.getItem(STORAGE_KEY);
    if (existing) {
      return existing;
    }
    const created = uuidv4();
    window.localStorage.setItem(STORAGE_KEY, created);
    return created;
  } catch {
    if (!memoryFallbackId) {
      memoryFallbackId = uuidv4();
    }
    return memoryFallbackId;
  }
}
