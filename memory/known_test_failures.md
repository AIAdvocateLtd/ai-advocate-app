# Known pre-existing test failures (checked 2027-01-01)

Identical failures on the code before today's law-source changes (commit 952b145) — not caused by them.

## tests/test_lex2_2c_activation.py — 6 × test_unauthenticated_requests_rejected[...]
- Cause: test harness only. `TestClient(server.app)` runs on its own event loop while the module-level Motor client is bound
  to another loop → "Future attached to a different loop". The app code is not exercised.
- Behaviour verified live instead (preview, curl 2027-01-01): all 6 admin law-watch routes return 401 without a token,
  403 for a non-admin customer.
- Release risk: none. Fix later by giving the test its own Motor client / lifespan loop.

## tests/test_law_monitoring_post_baseline.py — test_estop_from_on_stays_off_after_release
- Cause: environment-dependent live API test. Needs the preview DB to hold the 17-law baseline and legislation.gov.uk to be
  reachable (preview has 0 records, site in maintenance), and the test runner blocks outbound HTTP unless AIA_LIVE_AI=1.
- Emergency-stop logic itself is covered by passing unit tests in test_lex2_2c_activation.py
  (test_emergency_kill_switch_blocks_everything etc.).
- Release risk: none.
