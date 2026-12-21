// SDK 서버 이벤트 조회 클라이언트 골격 — 사람이 서버의 로그 조회 API 에 맞게 채운다.
// 접속 정보는 환경 변수로만 받는다 (.env.example 참고).
export interface ServerEventQuery {
  event: string;
  /** epoch ms */
  since: number;
}

export async function fetchServerEvents(query: ServerEventQuery): Promise<unknown[]> {
  const base = process.env.SDK_SERVER_LOG_URL;
  if (!base) throw new Error('SDK_SERVER_LOG_URL 이 필요하다 (.env.example 참고)');
  const token = process.env.SDK_SERVER_LOG_TOKEN;
  const url = `${base}?event=${encodeURIComponent(query.event)}&since=${query.since}`;
  const res = await fetch(url, { headers: token ? { Authorization: `Bearer ${token}` } : {} });
  if (!res.ok) throw new Error(`서버 로그 조회 실패: HTTP ${res.status}`);
  return (await res.json()) as unknown[];
}
