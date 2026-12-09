import { readFileSync } from "node:fs";
import { runInNewContext } from "node:vm";
import { expect, it } from "vitest";

interface Capture {
  process(inputs: Float32Array[][]): boolean;
  port: { onmessage(): void };
}

it("downmixes PCM, clips both rails and flushes exactly the residual samples", () => {
  const messages: unknown[] = [];
  let processor!: new () => Capture;
  runInNewContext(
    readFileSync(
      new URL("../public/worklets/capture.js", import.meta.url),
      "utf8",
    ),
    {
      AudioWorkletProcessor: class {
        port = { postMessage: (value: unknown) => messages.push(value) };
      },
      registerProcessor: (_: string, ctor: new () => Capture) => {
        processor = ctor;
      },
      Int16Array,
    },
  );
  const capture = new processor();
  const left = new Float32Array(803).fill(1);
  const right = new Float32Array(803).fill(-1);
  left.set([2, -2, 0.5], 800);
  right.set([2, -2, 0.5], 800);
  expect(capture.process([[left, right]])).toBe(true);
  expect(messages).toHaveLength(1);
  expect([...new Int16Array(messages[0] as ArrayBuffer)]).toEqual(
    Array(800).fill(0),
  );
  capture.port.onmessage();
  expect([...new Int16Array(messages[1] as ArrayBuffer)]).toEqual([
    32767, -32768, 16384,
  ]);
  expect(messages[2]).toBe("flushed");
  expect(capture.process([[left, right]])).toBe(false);
});
