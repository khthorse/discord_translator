# iMac remote audio test harness

Production stays in its original checkout and Compose project. Use a separate checkout of this branch on the iMac, and a separate Discord translator bot account in a dedicated test guild/voice channel. The three existing speaker bots and their recordings are reused on Windows. Never reuse the production translator token for the test translator.

## iMac

From the production checkout:
```sh
cd ~/docker
git clone -b imac-cpu-test-harness https://github.com/khthorse/discord_translator.git wookie-translator-test
cd wookie-translator-test
cp .env.test.example .env.test
chmod 600 .env.test
nano .env.test
```

Populate TEST_DISCORD_TOKEN and TEST_DISCORD_CLIENT_ID with the separate test translator credentials; set AUDIO_TEST_GUILD_ID, AUDIO_TEST_CHANNEL_ID and a random AUDIO_TEST_CONTROL_TOKEN (generate with openssl rand -hex 32). Set the original speaker IDs if they differ from the template. Invite the test translator with Connect and View Channel permissions, and enable Message Content Intent if needed. Keep credentials private.

```sh
docker compose --env-file .env.test -f compose.cpu.test.yaml up -d --build
docker compose --env-file .env.test -f compose.cpu.test.yaml ps
```

The test stack shares only the cached model files with production; bot data and networks are separate. It has no tunnel service. The test control port is published on iMac loopback only.

## Windows

Use a separate checkout of this branch. Copy your original local audio-tests/fixtures directory into it; the files are intentionally not committed. Copy .env.runner.example to .env.runner and fill in the same control token, guild/channel IDs and paired original speaker tokens. Do not copy production credentials.

```powershell
npm --prefix audio-tests ci
npm --prefix audio-tests test
```

In a separate PowerShell terminal keep an SSH tunnel open:
```powershell
ssh -N -L 8766:127.0.0.1:8766 kim@192.168.86.45
```

Run a short test from the repository root:
```powershell
npm --prefix audio-tests run audio-test -- short --language-mode auto --run-id tiny-t4-auto-01
```

The existing deterministic short/long playback schedule and configured/auto speaker hints are preserved. Use unique run IDs. If the runner is interrupted, use the stop action to drain/leave.

## Metrics

In another iMac terminal, before playback:
```sh
python3 audio-tests/runner/monitor_linux.py tiny-t4-auto-01
```

Stop the monitor with Ctrl+C after the run. Resource CSVs are in audio-tests/results. Copy translator JSONL to the same directory:
```sh
mkdir -p audio-tests/results
docker compose --env-file .env.test -f compose.cpu.test.yaml cp bot:/data/audio-test-logs/tiny-t4-auto-01.jsonl audio-tests/results/
```

The JSONL includes queue and per-stage service timings but does not contain transcripts. Docker CPU percentages can exceed 100% on multicore systems. Host CPU is normalized to 100%. Use the same fixture files and run IDs per configuration; production should be idle during tests. For stricter isolated measurement, stop production Whisper temporarily only during a scheduled test window and restore afterward; do not stop unrelated services.

Compare tiny/base at 4, 6, 8 Whisper threads with Marian 2 threads, beam 4, one concurrent job. Change WHISPER_MODEL and WHISPER_CPU_THREADS in .env.test and recreate the test Whisper service before each round. Start with short auto and configured runs before long tests. Verify real translation quality separately using consented recordings or reference transcripts.

Stop test services when done:
```sh
docker compose --env-file .env.test -f compose.cpu.test.yaml down
```
