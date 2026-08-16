import assert from "node:assert/strict";
import { isJobCancellable } from "../lib/documents/ui";
import { check, finish } from "./harness";

check("isJobCancellable allows queued", () => {
  assert.equal(isJobCancellable("queued"), true);
});

check("isJobCancellable allows retry_scheduled", () => {
  assert.equal(isJobCancellable("retry_scheduled"), true);
});

check("isJobCancellable rejects claimed", () => {
  assert.equal(isJobCancellable("claimed"), false);
});

check("isJobCancellable rejects processing", () => {
  assert.equal(isJobCancellable("processing"), false);
});

check("isJobCancellable rejects succeeded", () => {
  assert.equal(isJobCancellable("succeeded"), false);
});

check("isJobCancellable rejects failed", () => {
  assert.equal(isJobCancellable("failed"), false);
});

check("isJobCancellable rejects cancelled", () => {
  assert.equal(isJobCancellable("cancelled"), false);
});

check("isJobCancellable rejects dead_lettered", () => {
  assert.equal(isJobCancellable("dead_lettered"), false);
});

finish("All orchestration UI helper tests passed.");
