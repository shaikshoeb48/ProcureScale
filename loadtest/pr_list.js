import http from 'k6/http';
import { check, sleep } from 'k6';

export const options = {
    stages: [
        { duration: '20s', target: 50 },
        { duration: '30s', target: 200 },
        { duration: '10s', target: 0 },
    ],
    thresholds: {                              // pass/fail rules, like a test assertion
        http_req_duration: ['p(95)<500'],        // 95% of requests faster than 500 ms
        http_req_failed: ['rate<0.01'],          // less than 1% errors
    },
};

export default function () {                 // each VU runs this in a loop
    const res = http.get('http://localhost:8000/api/purchase-requisitions/');
    check(res, { 'status 200': (r) => r.status === 200 });
    // sleep(1);                                  // "think time": a real user pauses between clicks
}