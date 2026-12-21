// 웹 화면 스냅샷 — screen-explorer 의 웹 탐색용. appium-mcp 는 Android·iOS 기기 전용이라
// 웹은 WebdriverIO 로 페이지를 열어 DOM 을 저장하고, screen-explorer 가 그 파일을 읽어 screen-map 을 쓴다.
//
// 사용: QA_BASE_URL=https://<대상> npx --no-install tsx .qa/scripts/snapshot_web.ts
// 입력: exploration/web/requests.json  (screen-explorer 가 1차에 쓴다)
//   {"schema_version":1,"requests":[{"screen":"login","path":"/login","steps":[]},
//     {"screen":"list","path":"/login","steps":[{"fill":["[data-testid=login-username]","${QA_USER}"]},
//                                              {"click":"[data-testid=login-submit]"},
//                                              {"waitFor":"[data-testid=list]"}]}]}
//   fill 값의 ${ENV} 는 환경 변수로 풀린다 — 자격증명을 파일에 쓰지 않는다 (Gate G7).
// 출력: exploration/web/snapshots/<screen>.html, <screen>.png
import fs from 'node:fs/promises';
import path from 'node:path';
import { remote } from 'webdriverio';

type Step = { click: string } | { fill: [string, string] } | { waitFor: string };
interface Req { screen: string; path: string; steps?: Step[] }

const base = process.env.QA_BASE_URL;
if (!base) {
  console.error('QA_BASE_URL 이 필요하다');
  process.exit(2);
}
const expand = (v: string) => v.replace(/\$\{(\w+)\}/g, (_, k: string) => process.env[k] ?? '');

const reqFile = path.resolve('exploration/web/requests.json');
const { requests } = JSON.parse(await fs.readFile(reqFile, 'utf-8')) as { requests: Req[] };
const outDir = path.resolve('exploration/web/snapshots');
await fs.mkdir(outDir, { recursive: true });

const browser = await remote({
  logLevel: 'error',
  capabilities: { browserName: 'chrome', 'goog:chromeOptions': { args: ['--headless=new', '--window-size=1280,800', '--no-sandbox'] } },
});
let failed = 0;
try {
  for (const r of requests) {
    try {
      await browser.url(new URL(r.path, base).href);
      for (const step of r.steps ?? []) {
        if ('click' in step) await (await browser.$(step.click)).click();
        else if ('fill' in step) await (await browser.$(step.fill[0])).setValue(expand(step.fill[1]));
        else await (await browser.$(step.waitFor)).waitForDisplayed({ timeout: 10_000 });
      }
      await fs.writeFile(path.join(outDir, `${r.screen}.html`), await browser.getPageSource());
      await browser.saveScreenshot(path.join(outDir, `${r.screen}.png`));
      console.log(`스냅샷: ${r.screen}`);
    } catch (err) {
      failed += 1;
      console.error(`실패: ${r.screen} — ${(err as Error).message.split('\n')[0]}`);
    }
  }
} finally {
  await browser.deleteSession();
}
process.exit(failed ? 1 : 0);
