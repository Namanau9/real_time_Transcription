import { expect, it, vi } from "vitest";
import { Recorder } from "./recorder";
it("reports denied microphone access and closes the audio context", async () => {
  const close = vi.fn();
  vi.stubGlobal(
    "AudioContext",
    class {
      resume = vi.fn();
      close = close;
    },
  );
  vi.stubGlobal("navigator", {
    mediaDevices: {
      getUserMedia: () => Promise.reject(Error("Permission denied")),
    },
  });
  const cb = { state: vi.fn(), error: vi.fn(), words: vi.fn(), level: vi.fn() };
  await new Recorder(cb).start("auto");
  expect(cb.state.mock.calls.flat()).toEqual(["Connecting", "Interrupted"]);
  expect(cb.error).toHaveBeenCalledWith("Permission denied");
  expect(close).toHaveBeenCalledOnce();
  vi.unstubAllGlobals();
});
