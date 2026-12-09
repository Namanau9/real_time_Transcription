import { defineConfig } from "@playwright/test";
export default defineConfig({
  testDir: "./e2e",
  timeout: 150000,
  workers: 1,
  use: {
    baseURL: "http://localhost:8080",
    permissions: ["microphone"],
    launchOptions: {
      executablePath: process.env.CHROME_BIN,
      args: [
        "--use-fake-ui-for-media-stream",
        "--use-fake-device-for-media-stream",
        "--use-file-for-fake-audio-capture=" + process.env.TEST_AUDIO,
      ],
    },
  },
});
