# Page Object 패턴

## 인터페이스 + 플랫폼별 구현

```ts
// src/pages/login.ts — 플랫폼 공통 인터페이스
export interface LoginPage {
  open(): Promise<void>;
  loginAs(role: 'valid' | 'invalid'): Promise<void>;
  errorText(): Promise<string>;
}
```

```ts
// src/pages/web/login.ts — locator 는 여기만
import type { LoginPage } from '../login';

export class WebLoginPage implements LoginPage {
  private username = '[data-testid="login-username"]';   // screen-map: login/username
  private submit = '[data-testid="login-submit"]';       // screen-map: login/submit

  async open() { await browser.url('/login'); }
  async loginAs(role: 'valid' | 'invalid') {
    await $(this.username).setValue(process.env[role === 'valid' ? 'QA_USER' : 'QA_BAD_USER'] ?? '');
    await $(this.submit).click();
  }
  async errorText() { return $('[data-testid="login-error"]').getText(); }
}
```

모바일은 `src/pages/android/login.ts` 에 `$('~login-username')`(accessibility id) 같은 선택자로 같은
인터페이스를 구현한다.

## registry

```ts
// src/pages/index.ts
login: { web: () => new WebLoginPage(), android: () => new AndroidLoginPage() } as Factory<LoginPage>,
```

플랫폼 구현이 없는 화면을 step 이 부르면 `getPage` 가 "구현이 없다" 로 실패한다 — 그 플랫폼의 시나리오에
태그가 잘못 붙었거나 구현이 빠진 것이다.

## step 쪽

```ts
// src/steps/login.steps.ts
import { Given, When, Then } from '@cucumber/cucumber';
import { expect } from '@wdio/globals';
import { getPage } from '../pages';
import type { LoginPage } from '../pages/login';
import type { QaWorld } from '../support/world';

Given('로그인 화면이다', async function (this: QaWorld) { await getPage<LoginPage>(this, 'login').open(); });
When('사용자가 올바른 계정으로 로그인한다', async function (this: QaWorld) { await getPage<LoginPage>(this, 'login').loginAs('valid'); });
Then('오류 메시지가 보인다', async function (this: QaWorld) {
  expect(await getPage<LoginPage>(this, 'login').errorText()).not.toBe('');
});
```
