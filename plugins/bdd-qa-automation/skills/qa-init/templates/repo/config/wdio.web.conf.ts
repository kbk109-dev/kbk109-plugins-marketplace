import { baseConfig } from './wdio.base.conf';

const args = ['--window-size=1280,800', '--no-sandbox'];
if (!process.env.QA_HEADED) args.push('--headless=new');

export const config = {
  ...baseConfig,
  baseUrl: process.env.QA_BASE_URL,
  capabilities: [{ browserName: 'chrome', 'goog:chromeOptions': { args } }],
};
