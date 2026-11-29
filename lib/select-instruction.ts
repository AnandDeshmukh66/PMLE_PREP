const CHOOSE_RE = /\(?choose\s+(two|three|four|2|3|4)\.?\)?/i;
const CHOOSE_N: Record<string, number> = { two: 2, "2": 2, three: 3, "3": 3, four: 4, "4": 4 };

/** The answer count a stem's own "(Choose N)" instruction asks for, or 0 when the source prints none. */
export function chooseCount(stem: string): number {
  const m = CHOOSE_RE.exec(stem);
  return m ? CHOOSE_N[m[1].toLowerCase()] : 0;
}

/**
 * Instruction shown above a multi-select question. A count is shown only when the source's stem states it; when
 * multi-select is inferred from the answer key, a neutral instruction is used so the app never claims the source
 * printed a "(Choose N)" instruction or reveals the number of keyed answers.
 */
export function selectInstruction(stem: string, selectCount: number): string {
  return chooseCount(stem) ? `Choose ${selectCount}` : "Select the correct answer(s)";
}
