// Page Object 팩토리 — automation-engineer 와 healer 가 함께 쓴다 (유일한 공유 경로).
// 화면을 추가하면 아래 registry 에 한 줄 넣는다. 예:
//   import type { LoginPage } from './login';
//   import { WebLoginPage } from './web/login';
//   login: { web: () => new WebLoginPage(), android: () => new AndroidLoginPage() } as Factory<LoginPage>,
import type { Platform, QaWorld } from '../support/world';

export type Factory<T> = Partial<Record<Platform, () => T>>;

const registry: Record<string, Factory<object>> = {};

export function getPage<T extends object>(world: QaWorld, id: string): T {
  const make = registry[id]?.[world.platform];
  if (!make) throw new Error(`화면 '${id}' 의 ${world.platform} 구현이 없다 (src/pages/index.ts registry 확인)`);
  world.lastScreen = id;
  return make() as T;
}
