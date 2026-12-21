// 사람만 쓰는 파일이다. 실패한 시나리오의 아티팩트를 원본 그대로 남긴다 (재시도·가공 없음).
import { createHash } from 'node:crypto';
import fs from 'node:fs/promises';
import path from 'node:path';
import { After, Status } from '@cucumber/cucumber';
import { browser } from '@wdio/globals';
import type { QaWorld } from './world';

/** fingerprint.py 의 slug() 와 같은 규칙이어야 한다: sha1(uri + '\n' + name)[:12]. */
export function scenarioSlug(uri: string, name: string): string {
  const rel = path.relative(process.cwd(), path.resolve(uri)).split(path.sep).join('/');
  return createHash('sha1').update(`${rel}\n${name}`).digest('hex').slice(0, 12);
}

async function attempt(label: string, fn: () => Promise<void>, notes: string[]) {
  try {
    await fn();
  } catch (err) {
    notes.push(`${label}: ${(err as Error).message.split('\n')[0]}`);
  }
}

After(async function (this: QaWorld, { pickle, result }) {
  if (result?.status !== Status.FAILED) return;
  const runDir = path.resolve(process.env.QA_RUN_DIR ?? 'reports/local');
  const dir = path.join(runDir, 'artifacts', scenarioSlug(pickle.uri, pickle.name));
  await fs.mkdir(dir, { recursive: true });
  const notes: string[] = [];
  await attempt('screenshot', async () => {
    await browser.saveScreenshot(path.join(dir, 'screenshot.png'));
  }, notes);
  await attempt('page-source', async () => {
    await fs.writeFile(path.join(dir, 'page-source.xml'), await browser.getPageSource());
  }, notes);
  const logType = this.platform === 'android' ? 'logcat' : this.platform === 'ios' ? 'syslog' : 'browser';
  await attempt('console', async () => {
    const logs = await browser.getLogs(logType);
    await fs.writeFile(path.join(dir, 'console.json'), JSON.stringify(logs, null, 2));
  }, notes);
  await fs.writeFile(
    path.join(dir, 'meta.json'),
    JSON.stringify({ feature: pickle.uri, scenario: pickle.name, platform: this.platform,
                     screen: this.lastScreen, missing: notes }, null, 2),
  );
});
