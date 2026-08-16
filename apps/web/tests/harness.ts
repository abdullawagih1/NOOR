/**
 * Minimal shared harness for the tsx-run test files in this directory.
 *
 * Every test file used to redeclare the same `failures` counter, `check()`
 * wrapper, and exit-code epilogue; the runner behaviour (PASS/FAIL line per
 * check, non-zero exit when anything failed) is identical everywhere, so it
 * lives here once. Deliberately still dependency-free — no test framework is
 * introduced by this.
 */

let failures = 0;

/** Runs a synchronous check, recording rather than throwing on failure. */
export function check(name: string, fn: () => void): void {
  try {
    fn();
    console.log(`PASS  ${name}`);
  } catch (err) {
    failures += 1;
    console.log(`FAIL  ${name} — ${(err as Error).message}`);
  }
}

/** Same as `check`, for a check that needs to be awaited. */
export async function checkAsync(name: string, fn: () => void | Promise<void>): Promise<void> {
  try {
    await fn();
    console.log(`PASS  ${name}`);
  } catch (err) {
    failures += 1;
    console.log(`FAIL  ${name} — ${(err as Error).message}`);
  }
}

/** Prints `passedMessage` when everything passed, otherwise exits non-zero. */
export function finish(passedMessage: string): void {
  if (failures > 0) {
    console.log(`\n${failures} test(s) failed.`);
    process.exit(1);
  }
  console.log(`\n${passedMessage}`);
}
