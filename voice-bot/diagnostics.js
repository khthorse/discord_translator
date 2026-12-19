import fs from 'node:fs';
import path from 'node:path';

const LIMIT = 2 * 1024 * 1024;
const numeric = ['durationMs','totalDurationMs','queueWaitMs','waiting','active','limit','pending','bytes','translationCount','runningJobs','pendingJobs','waitingJobs','outputPending','discordPending'];
const timingKeys = ['queueMs','sttMs','correctionMs','translationMs','totalMs'];
export function createDiagnosticLog(dataDir) {
  const dir = path.join(dataDir, 'diagnostics');
  const fileFor = guildId => {
    if (!/^\d{17,20}$/.test(String(guildId))) throw new Error('Invalid guild ID');
    return path.join(dir, guildId + '.jsonl');
  };
  function record(event, fields = {}) {
    if (!fields.guildId) return;
    try {
      const file = fileFor(fields.guildId);
      fs.mkdirSync(dir, { recursive: true, mode: 0o700 });
      const row = { timestamp: new Date().toISOString(), event };
      for (const key of numeric) if (Number.isFinite(fields[key])) row[key] = fields[key];
      for (const key of ['hasOriginal','discordDeliveryBlocked']) if (typeof fields[key] === 'boolean') row[key] = fields[key];
      if (/^[a-z]{2,3}$/.test(fields.sourceLanguage || '')) row.sourceLanguage = fields.sourceLanguage;
      if (fields.timings) {
        row.timings = {};
        for (const key of timingKeys) if (Number.isFinite(fields.timings[key])) row.timings[key] = fields.timings[key];
      }
      // Never persist raw errors, message content, identifiers of speakers, or tokens.
      if (fields.error) row.error = true;
      const line = JSON.stringify(row) + '\n';
      if (fs.existsSync(file) && fs.statSync(file).size + Buffer.byteLength(line) > LIMIT) {
        fs.rmSync(file + '.1', { force: true });
        fs.renameSync(file, file + '.1');
      }
      fs.appendFileSync(file, line, { mode: 0o600 });
    } catch { console.warn('Diagnostic log write failed'); }
  }
  function exportRecent(guildId, hours = 24) {
    const file = fileFor(guildId);
    const cutoff = Date.now() - Math.min(24, Math.max(1, hours)) * 3600000;
    const lines = [];
    for (const name of [file + '.1', file]) {
      if (!fs.existsSync(name)) continue;
      for (const line of fs.readFileSync(name, 'utf8').split('\n')) {
        try { if (Date.parse(JSON.parse(line).timestamp) >= cutoff) lines.push(line); } catch {}
      }
    }
    return Buffer.from(lines.join('\n') + (lines.length ? '\n' : ''));
  }
  return { record, exportRecent };
}
