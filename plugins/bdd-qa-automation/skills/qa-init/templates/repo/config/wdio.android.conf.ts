import fs from 'node:fs';
import path from 'node:path';
import { baseConfig, runDir } from './wdio.base.conf';

// 기기·앱 capabilities 는 config/capabilities/android.json 에서 읽는다 (사람이 채운다).
const caps = JSON.parse(fs.readFileSync(path.resolve('config/capabilities/android.json'), 'utf-8'));

export const config = {
  ...baseConfig,
  services: [['appium', { logPath: runDir, args: { relaxedSecurity: false } }]],
  capabilities: [{ platformName: 'Android', 'appium:automationName': 'UiAutomator2', ...caps }],
};
