import fs from 'node:fs';
import path from 'node:path';
import { baseConfig, runDir } from './wdio.base.conf';

// iOS 실기기는 WebDriverAgent 서명(xcodeOrgId 등)이 필요하다 — config/capabilities/ios.json 에 사람이 채운다.
const caps = JSON.parse(fs.readFileSync(path.resolve('config/capabilities/ios.json'), 'utf-8'));

export const config = {
  ...baseConfig,
  services: [['appium', { logPath: runDir }]],
  capabilities: [{ platformName: 'iOS', 'appium:automationName': 'XCUITest', ...caps }],
};
