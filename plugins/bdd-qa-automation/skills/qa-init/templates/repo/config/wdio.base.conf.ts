// 사람만 쓰는 파일이다 (에이전트 쓰기 금지). 플랫폼 공통 WDIO 설정.
import path from 'node:path';
import type { Options } from '@wdio/types';

export const runDir = path.resolve(process.env.QA_RUN_DIR ?? 'reports/local');

export const baseConfig: Options.Testrunner = {
  runner: 'local',
  specs: [path.resolve('features/**/*.feature')],
  maxInstances: 1,
  logLevel: 'warn',
  framework: 'cucumber',
  reporters: ['spec'],
  // 회귀 판정의 일관성: 재시도로 가린 실패는 flaky 판정을 못 한다. 재실행은 triage 가 한다.
  specFileRetries: 0,
  cucumberOpts: {
    import: [path.resolve('src/support/**/*.ts'), path.resolve('src/steps/**/*.ts')],
    tags: process.env.QA_TAGS ?? '',
    retry: 0,
    timeout: 60_000,
    failAmbiguousDefinitions: true,
    format: [`json:${path.join(runDir, 'cucumber.json')}`],
  },
};
