# Released baseline

Commands ran with the project Python environment on production base fad8a70. The target in each row was naruto-1000y-p4-s3.

| Command | Exit | Observation |
|---|---:|---|
| python -m copycat.preflight TARGET --stage script --json | 0 | 0 active errors, 0 warnings, 227 existing waivers |
| python -m copycat.handover check TARGET | 0 | 0 errors, warnings or skipped checks |
| python -m copycat.preflight TARGET --json | 1 | 142 missing asset files, 5 skipped checks, 227 existing waivers |
| python -m copycat.produce status TARGET | 1 | 142 vault images missing |

The full baseline cannot yet establish a green picture stage. The image host returned HTTP 403 at the environment proxy. No new production package has passed acceptance. Provider spend so far is $0.

The native single-id restore for nr_0255 exited 1 with ProxyError even after installing the HTTP client and retrying with network escalation. The vault lists static.wikia.nocookie.net as its only source hostname.

Baseline pytest -q ran on an isolated archive to protect production directories. Exit 1 after 140.75 seconds, with 723 passed, 11 failed, 5 setup errors and 7 skipped. Missing images included nr_0389 and nr_1535. The suite also reported a grid slot straddling a run and packaging IndexError exceptions. These observations precede factory code and require separate diagnosis once the media is restored.
