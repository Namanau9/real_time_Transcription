interface Callbacks {
  state(value: string): void;
  words(text: string, final: boolean): void;
  level(value: number): void;
  error(value: string): void;
}
export class Recorder {
  private stream?: MediaStream;
  private socket?: WebSocket;
  private context?: AudioContext;
  private node?: AudioWorkletNode;
  private timer?: ReturnType<typeof setTimeout>;
  private disposed = false;
  private sequence = 0;
  constructor(private cb: Callbacks) {}
  dispose() {
    this.disposed = true;
    clearTimeout(this.timer);
    this.stream?.getTracks().forEach((track) => track.stop());
    if (this.context && this.context.state !== "closed")
      void this.context.close();
    this.socket?.close();
  }
  private fail(message: string) {
    if (this.disposed) return;
    this.dispose();
    this.cb.error(message);
    this.cb.state("Interrupted");
  }
  async start(language: string) {
    this.cb.state("Connecting");
    this.timer = setTimeout(
      () =>
        this.fail(
          "Connection timed out. Check microphone permission and retry.",
        ),
      30000,
    );
    try {
      this.context = new AudioContext({
        sampleRate: 16000,
        sinkId: { type: "none" },
      } as AudioContextOptions);
      await this.context.resume();
      this.stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      if (this.disposed) {
        this.dispose();
        return;
      }
      await this.context.audioWorklet.addModule("/worklets/capture.js");
      if (this.disposed) return;
      const audio = this.context;
      const source = audio.createMediaStreamSource(this.stream);
      const node = (this.node = new AudioWorkletNode(audio, "capture"));
      const ws = (this.socket = new WebSocket(
        (import.meta.env.VITE_WS_URL ||
          ((location.protocol === "https:" ? "wss://" : "ws://") +
            location.host +
            "/ws/transcribe")),
      ));
      this.stream.getAudioTracks()[0].onended = () =>
        this.fail("Microphone disconnected. Check history for saved segments.");
      ws.onopen = () =>
        ws.send(
          JSON.stringify({
            type: "start",
            protocol_version: 1,
            channels: 1,
            sample_rate: 16000,
            encoding: "pcm_s16le",
            language,
          }),
        );
      ws.onclose = ws.onerror = () =>
        this.fail(
          "Connection interrupted. Check history and start a new recording.",
        );
      ws.onmessage = (e) => {
        const event = JSON.parse(e.data);
        if (event.type === "error") return this.fail(event.message);
        if (event.type === "ready") {
          clearTimeout(this.timer);
          source.connect(node);
          node.connect(audio.destination);
          this.cb.state("Recording");
        }
        if (event.type === "partial") this.cb.words(event.text, false);
        if (event.type === "final" && event.sequence > this.sequence) {
          this.sequence = event.sequence;
          this.cb.words(event.text, true);
        }
        if (event.type === "completed") {
          this.dispose();
          this.cb.state("Saved");
        }
      };
      node.port.onmessage = (e) => {
        if (this.disposed || ws.readyState !== WebSocket.OPEN) return;
        if (e.data === "flushed") {
          ws.send(JSON.stringify({ type: "stop" }));
          this.stream?.getTracks().forEach((t) => t.stop());
          return;
        }
        if (ws.bufferedAmount > 960000)
          return this.fail("Network too slow. Recording interrupted.");
        const values = new Int16Array(e.data);
        this.cb.level(
          Math.sqrt(
            values.reduce((sum, x) => sum + (x / 32768) ** 2, 0) /
              values.length,
          ),
        );
        ws.send(e.data);
      };
    } catch (e) {
      this.fail(e instanceof Error ? e.message : "Microphone unavailable");
    }
  }
  stop() {
    this.cb.state("Finalizing");
    this.node?.port.postMessage("flush");
    this.timer = setTimeout(
      () => this.fail("Save acknowledgement timed out. Check history."),
      45000,
    );
  }
}
