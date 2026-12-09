# Pre-production survey

Production base `fad8a70e42f177bd91d74738e049273ee07b9b9f`. The reference project is `naruto-1000y-p4-s3`.

| Source | Existing responsibility and integration point |
|---|---|
| CLAUDE.md, CONTRACT §§1, 34, 35 | The script drives casting and visuals. New projects select shot timebase and living camera before audio. Keep renderer defaults for shipped projects. |
| PRODUCTION, PREFLIGHT, ENGINE_DECISIONS | The scheduler tracks stale stages. Script checks run independently of paid audio. Waivers are explicit. Picture changes require exact regression evidence. |
| ART, ORIGINAL_IP, THRILLER_STYLE | Illustrated panels and thriller rigs are separate production systems. Franchise configuration and rights metadata belong with their own assets. |
| PART3_STRATEGY, CREATIVE_REVIEW | Beast targets express story density. Visual review checks real frames for continuity and coverage. |
| SPRINT, PERFORMANCE, handoff/CHECKPOINT | Engine benchmarks and the production editor's chronological record. Render throughput measures machine time. Owner labor needs separate evidence. |
| preflight, script_tools | Script shape, speakers, register, pacing, narrative structure and film checks. Audio and picture stages depend on local media. Preserve waived and skipped results. |
| handover | Computed counters and endpoint plus curated story state. Use check for read-only continuity. Build and film can write into production. |
| qa_verify, frame_qa | Inspect encoded outputs including freeze and integrity. A pre-voice plan cannot prove final QA. |
| neardup, domain_gate, franchise | Near-identical image detection and franchise-specific asset admission. Naruto scripts require anime_naruto. The mapper rejects anime_whatif as an unknown engine domain. |
| mapper, whitelist | Turn voiced timings and beat visuals into shots using continuity labels, overrides, subject and expression matching, usage and near-duplicate checks. The whitelist is keyed by asset id. |
| vault_fetch, scene, sharingan_edit | Restore source stills using source URLs and dHash. Rebuild composite and eye-edit recipes. Composite restore temporarily writes the vault even when it restores its original bytes. Use isolated staging for that operation. |
| inserts, inserts_s1, clone_grid | Existing designed props and multi-face layouts, suitable for recipe references. |
| S1–S3 plan directories | cfg_base sets timing/camera. S3 gen defines pin and duo overrides, plan_s3 schedules cuts and power effects, wl_s3 provides verified labels, crops computes framing. These are production writers. Read their output. |
| packaging, thumbnail family | Metadata, chapters and engagement copy. Eight thumbnail modules range from generic layer composition to bespoke campaign variants. Use thumbnail.compose_layers for compatible recipes. |
| shorts, delivery, encode_bench | Whole-beat vertical excerpts with an end card, performance direction, and delivery encode comparison. The latter requires a master. |
| voicecast, cast_director, registers, pronunciation and pronunciation_naruto | Character voice identity, casting, performance registers and spoken-string transformations. The factory can inspect casting without auditioning or synthesizing. |
| Released S3 media evidence | Metadata, captions, QA report and JPG/PNG thumbnail pairs are tracked. The local vault stills and build audio are a separate dependency. |

## Contract differences affecting acceptance

The real Naruto vault stores its assets in a list with an id per entry. A sidecar dictionary needs an explicit adapter. Native preflight compares the script domain directly to the franchise configuration. Package-level domain tags and engine-facing script tags therefore need an agreed mapping. S3 retains a project-local audio timeline but native preflight looks for the build timing file.

The production handoff resolved the domain decision. Both the package and scripts use anime_naruto and franchise naruto. The package also records format whatif. Native timing fixtures are available in handoff/codex/build_json.tgz.
