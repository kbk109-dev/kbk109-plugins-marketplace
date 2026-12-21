// Gate G2 의 dry-run 이 읽는 프로필. 실제 실행(WDIO)의 cucumberOpts 와 같은 경로를 본다.
export default {
  paths: ['features/**/*.feature'],
  import: ['src/support/**/*.ts', 'src/steps/**/*.ts'],
};
