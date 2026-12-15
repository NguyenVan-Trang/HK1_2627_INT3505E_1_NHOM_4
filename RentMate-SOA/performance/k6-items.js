import http from 'k6/http';
import { check } from 'k6';
import { Rate } from 'k6/metrics';

// Read-only workload for the public, paginated item-list endpoint.
// Override with: k6 run -e BASE_URL=... -e VUS=... -e DURATION=... performance/k6-items.js
const BASE_URL = (__ENV.BASE_URL || 'http://127.0.0.1:5000/api/v1').replace(/\/$/, '');
const VUS = Number(__ENV.VUS || 10);
const DURATION = __ENV.DURATION || '60s';

const apiCheckFailures = new Rate('api_check_failures');

export const options = {
  vus: VUS,
  duration: DURATION,
  summaryTrendStats: ['avg', 'min', 'med', 'max', 'p(50)', 'p(90)', 'p(95)', 'p(99)'],
};

export default function () {
  const response = http.get(`${BASE_URL}/items?page=1&limit=10`, {
    headers: { Accept: 'application/json' },
    tags: { endpoint: 'GET /items', workload: 'list_items_paginated' },
  });

  let body;
  try {
    body = response.json();
  } catch (_) {
    body = null;
  }

  const checksPassed = check(response, {
    'status is 200': (r) => r.status === 200,
    'content type is JSON': (r) => (r.headers['Content-Type'] || '').includes('application/json'),
    'response has data array': () => body !== null && Array.isArray(body.data),
    'response has pagination metadata': () => body !== null && body.meta !== undefined
      && Number.isInteger(body.meta.page)
      && Number.isInteger(body.meta.limit)
      && Number.isInteger(body.meta.total),
  });

  apiCheckFailures.add(!checksPassed);
}
