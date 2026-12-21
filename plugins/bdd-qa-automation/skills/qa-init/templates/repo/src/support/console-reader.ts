// SDK 샘플앱 콘솔 리더 골격 — 사람이 SDK 의 로그 규약에 맞게 채운다 (qa-init 에서 sdk 를 골랐을 때만 설치).
import { browser } from '@wdio/globals';

export interface ConsoleLine {
  timestamp: number;
  message: string;
}

/** since(epoch ms) 이후 콘솔 줄 중 pattern 과 맞는 것. android=logcat, ios=syslog. */
export async function readConsole(platform: 'android' | 'ios', since: number, pattern: RegExp): Promise<string[]> {
  const entries = (await browser.getLogs(platform === 'android' ? 'logcat' : 'syslog')) as ConsoleLine[];
  return entries.filter((e) => e.timestamp >= since && pattern.test(e.message)).map((e) => e.message);
}
