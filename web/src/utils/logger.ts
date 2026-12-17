type Fields = Record<string, unknown>;

/** Structured browser logging. Pass ids and codes only, never question text. */
export const logger = {
  error(event: string, fields: Fields = {}): void {
    console.error(JSON.stringify({ level: "error", event, ...fields }));
  },
};
