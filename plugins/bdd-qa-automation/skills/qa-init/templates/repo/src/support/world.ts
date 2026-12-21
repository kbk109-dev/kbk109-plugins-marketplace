// 사람만 쓰는 파일이다. step 정의는 플랫폼을 모른다 — Page Object 팩토리가 world.platform 으로 고른다.
import { World, setWorldConstructor } from '@cucumber/cucumber';

export type Platform = 'android' | 'ios' | 'web';

export class QaWorld extends World {
  readonly platform: Platform = (process.env.QA_PLATFORM as Platform | undefined) ?? 'web';
  /** 가장 최근에 getPage() 로 얻은 화면 id — 실패 지문(fingerprint.py)의 '화면 id' 가 된다. */
  lastScreen: string | null = null;
}

setWorldConstructor(QaWorld);
