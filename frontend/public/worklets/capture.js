class Capture extends AudioWorkletProcessor {
  constructor() {
    super();
    this.frame = new Int16Array(800);
    this.used = 0;
    this.done = false;
    this.port.onmessage = () => {
      this.done = true;
      if (this.used)
        this.port.postMessage(this.frame.slice(0, this.used).buffer);
      this.port.postMessage("flushed");
    };
  }
  process(inputs) {
    if (this.done) return false;
    const channels = inputs[0];
    if (!channels.length) return true;
    for (let i = 0; i < channels[0].length; i++) {
      let sample = 0;
      for (const channel of channels) sample += channel[i];
      sample = Math.max(-1, Math.min(1, sample / channels.length));
      this.frame[this.used++] = Math.round(
        sample * (sample < 0 ? 32768 : 32767),
      );
      if (this.used === this.frame.length) {
        this.port.postMessage(this.frame.buffer, [this.frame.buffer]);
        this.frame = new Int16Array(800);
        this.used = 0;
      }
    }
    return true;
  }
}
registerProcessor("capture", Capture);
